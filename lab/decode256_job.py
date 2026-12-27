"""HERESY 3421 · a take's own latents decoded by the 256 chain (U1, the latent upscaler, then D256-W, the 256 decoder), in the lab's environment.

    decode256_job.py LATENTS.f32 OUT.wav U1.safetensors D256.safetensors

The latents file is the engine's (int32 2, int32 frames, int32 64, then frames × 64 float32). The chain is lab/vae256/yue2_vae_rs256.py (the
public kit of goldhub/YuE2-VAE-RS-x3, float32, its tiled decode exact to the whole one). On a card when CUDA_VISIBLE_DEVICES names one, else
the processor. DECODE256_CORE (HERESY 3533), the frames of a tile where the card is small: the halo is the decoder's whole reach
whatever the tile, so the sound is the same. The sound is written as the engine writes a take's (48 kHz stereo, 24-bit); a peak over full scale is brought down to −0.1 dBFS
by one gain for the song, said in the reply (the decoders are unclipped; a take is not). Prints one JSON line."""
import json
import os
import struct
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vae256"))


def read_latents(path):
    with open(path, "rb") as f:
        head = f.read(12)
        nd, frames, dim = struct.unpack("<iii", head)
        if nd != 2 or dim != 64 or frames <= 0:
            raise ValueError(f"{path}: not a take's latents (dims {nd}, {frames} × {dim})")
        z = np.frombuffer(f.read(), dtype="<f4")
    if z.size != frames * 64:
        raise ValueError(f"{path}: {z.size} numbers for {frames} frames of 64")
    return z.reshape(frames, 64)


def main():
    lat, out, u1, d256 = sys.argv[1:5]
    t0 = time.time()
    import torch
    import soundfile as sf
    import yue2_vae_rs256 as C
    dev = "cuda" if torch.cuda.is_available() and os.environ.get("CUDA_VISIBLE_DEVICES", "") != "" else "cpu"
    z = torch.from_numpy(read_latents(lat).T.copy())[None]
    chain = C.load_chain(u1, d256, dev)
    core = os.environ.get("DECODE256_CORE")
    y = chain.decode_tiled(z, **({"core_frames": max(64, int(core))} if core else {}))[0].numpy().T.astype(np.float64)        # [n, 2]
    peak = float(np.abs(y).max()) if y.size else 0.0
    gain = 1.0
    if peak > 1.0:
        gain = 10 ** (-0.1 / 20) / peak
        y = y * gain
    sf.write(out, y, 48000, subtype="PCM_24", format="WAV")
    print(json.dumps({"seconds": round(len(y) / 48000, 3), "frames": int(z.shape[-1]), "peak": round(peak, 4), "gain_db": round(20 * np.log10(gain), 2),
                      "device": dev, "took": round(time.time() - t0, 2)}), flush=True)


if __name__ == "__main__":
    main()
