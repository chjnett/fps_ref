"""build/<town_lm|exit_town_lm>_dn.npy -> demo/*.webp (sRGB curve, values divided by 4, like encode_exit_lm.py). System python."""
import numpy as np, os
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in ("town_lm", "exit_town_lm"):
    a = np.load(R + f"/build/{n}_dn.npy"); print(n, a.shape, "p50 %.3f p90 %.3f p99 %.3f max %.1f" % (*np.percentile(a.max(2), (50, 90, 99)), a.max()))
    v = np.clip(a / 4, 0, 1); v = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055); v = v * 255 + np.random.default_rng(1).random(v.shape) - .5
    f = R + f"/demo/{n}.webp"; Image.fromarray(np.clip(np.round(v), 0, 255).astype(np.uint8)).save(f, quality=90, method=6); print("DONE", f, os.path.getsize(f) // 1000, "KB")
