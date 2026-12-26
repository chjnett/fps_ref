"""build/alley/lm_dn.npy -> demo/alley_lm.webp (sRGB curve, values divided by 4, as for the exit map). System python."""
import numpy as np, os
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = np.load(R + "/build/alley/lm_dn.npy"); SCALE = 4.0
print("p50 %.3f p90 %.3f p99 %.3f max %.1f" % (*np.percentile(a.max(2), (50, 90, 99)), a.max()))
v = np.clip(a / SCALE, 0, 1); v = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055); v = v * 255 + np.random.default_rng(1).random(v.shape) - .5
Image.fromarray(np.clip(np.round(v), 0, 255).astype(np.uint8)).save(R + "/demo/alley_lm.webp", quality=92, method=6); print("DONE", os.path.getsize(R + "/demo/alley_lm.webp") // 1000, "KB")
