#!/usr/bin/env python3
"""The sound decoder on ggml Vulkan: every operation on the card, and the sound the processor's float32 makes.

    tests/test-vulkan-decoder.py <build dir> <vae.gguf> [frames]

Runs test-vae three times on Vulkan0 over made-up latents: as it is; with GGML_VK_PREC_F32_ON_CPU=1, where the matrix products run on the
processor as before ggml-patches/0004; and on the CPU alone. Passes when no operation of the first leaves the card and its samples are
100 dB or more from the one before and 90 from the processor's (HERESY 3544: an Arc Pro B50 has 97.4 there, far under what is heard). On Mesa's processor driver: VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json GGML_VK_VISIBLE_DEVICES=0
"""
import array, math, os, random, re, subprocess, sys, tempfile

build, vae = sys.argv[1:3]
frames = int(sys.argv[3]) if len(sys.argv) > 3 else 32
tmp = tempfile.mkdtemp(prefix="vk-decoder-")
rnd = random.Random(1224)
lat = os.path.join(tmp, "latent.bin")
with open(lat, "wb") as f:
    array.array("f", (rnd.gauss(0, 1) for _ in range(frames * 64))).tofile(f)


def decode(tag, device, **env):
    out = os.path.join(tmp, tag + ".bin")
    r = subprocess.run([os.path.join(build, "test-vae"), "--device", device, vae, lat, str(frames), out], capture_output=True, text=True,
                       errors="replace", env={**os.environ, "YUE2_GGML_DEBUG": "1", "GGML_SCHED_DEBUG": "2", **env})
    if r.returncode:
        sys.exit(f"FAIL {tag}: test-vae ended with {r.returncode}\n{r.stderr[-1500:]}")
    where, off = "", 0
    for line in r.stderr.splitlines():
        if m := re.match(r"## SPLIT #\d+: (\S+)", line):
            where = m[1]
        elif line.startswith("node #") and where == "CPU":
            off += 1
    a = array.array("f")
    with open(out, "rb") as f:
        a.frombytes(f.read())
    ms = re.search(r"(\d+) ms", r.stderr[r.stderr.rfind("[VAE] Decoded"):])
    print(f"{tag:9} {off:4} operations on the processor, {ms[1] if ms else '?'} ms")
    return a, off


def snr(a, b):
    err = sum((x - y) ** 2 for x, y in zip(a, b))
    return math.inf if err == 0 else 10 * math.log10(sum(x * x for x in a) / err)


card, off = decode("card", "Vulkan0", GGML_VK_PREC_F32_ON_CPU="0")
before, off_before = decode("before", "Vulkan0", GGML_VK_PREC_F32_ON_CPU="1")
cpu, _ = decode("cpu", "CPU")
s1, s2 = snr(before, card), snr(cpu, card)
print(f"the card's sound from the one before: {s1:.1f} dB; from the processor's: {s2:.1f} dB")
ok = off == 0 and off_before > 0 and len(card) == len(before) == len(cpu) and s1 >= 100 and s2 >= 90
print("PASS" if ok else "FAIL")
sys.exit(not ok)
