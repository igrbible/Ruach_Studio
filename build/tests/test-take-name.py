"""HERESY 3501: the engine's rule of a take's name (src/take-name.h) against the lab's (lineage.bad_take), so what the one opens the other plays:
every character there is, first, inside and last, and 200,000 names made at random. Stricter than the lab in one thing, «..» inside a name.
    python3 tests/test-take-name.py <build>/test-take-name <the lab's folder>"""
import random
import subprocess
import sys

sys.path.insert(0, sys.argv[2])
import lineage  # noqa: E402

names = []
for c in range(0x110000):
    if not 0xD800 <= c < 0xE000:
        ch = chr(c)
        names += [ch, ch + "a", "a" + ch + "b", "a" + ch]
rnd = random.Random(3501)
signs = list("abYZ019 .-_~~~..") + ["é", "е", "ш", "歌", "🎵", "\u0301", "\u00a0", "\u202e", "/", "\\", ":", "\n", "~2", "~12", ".."]
names += ["".join(rnd.choice(signs) for _ in range(rnd.randint(1, 9))) for _ in range(200000)]
names += ["x" * n for n in (199, 200, 201, 202, 203)] + ["歌" * n for n in (200, 201, 202)]
got = subprocess.run([sys.argv[1], "--ask"], input="\n".join(n.encode().hex() for n in names) + "\n", capture_output=True, text=True, check=True).stdout.split()
assert len(got) == len(names), (len(got), len(names))
odd = [n for n, g in zip(names, got) if (g == "1") != (not lineage.bad_take(n) and ".." not in n)]
print("test-take-name.py: %d names, %d let through, %d judged otherwise than by the lab%s" % (len(names), got.count("1"), len(odd), " " + repr(odd[:20]) if odd else ""))
sys.exit(1 if odd else 0)
