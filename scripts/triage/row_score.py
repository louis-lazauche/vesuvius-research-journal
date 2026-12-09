"""Row detector: does an ink map contain rows of text (periodic lines with regular gaps)?

For each orientation theta (0..178 deg), the masked ink map is summed along lines at angle theta,
which gives a 1D profile across the hypothetical text lines. Real text gives a periodic profile
(lines of ink separated by interline gaps). The score is the strongest spectral peak of that
profile, in the band of plausible line pitches, divided by the median power in that band.
The final score is the max over theta. No orientation is assumed.

usage: row_score.py MAP.tif [MAP2.tif ...]   (8-bit or float ink maps; 9.362 um pixels assumed)
"""
import sys
import numpy as np, tifffile
from scipy import ndimage as ndi

PX = 9.362e-3          # mm per pixel
PITCH_MM = (3.0, 6.5)  # plausible line pitch on Herculaneum papyri (control PHerc0139: ~4.5 mm)
DS = 4                 # downsample factor (speed); pitch >= 2 mm = 213 px >> 4 px


def load(path):
    a = np.squeeze(tifffile.imread(path)).astype(np.float32)
    if a.ndim == 3: a = a.mean(0)
    if a.max() > 1.5: a /= 255.0
    return a


def row_score(p, mask=None):
    if mask is None: mask = p > 0
    p = ndi.zoom(np.where(mask, p, 0), 1 / DS, order=1)
    m = ndi.zoom(mask.astype(np.float32), 1 / DS, order=1) > 0.5
    m = ndi.binary_erosion(m, iterations=4)
    if m.sum() < 2000: return np.nan, np.nan, np.nan
    v = np.where(m, p - p[m].mean(), 0)
    best = (0.0, 0, 0.0)
    for th in range(0, 180, 2):
        r = ndi.rotate(v, th, reshape=True, order=1)
        rm = ndi.rotate(m.astype(np.float32), th, reshape=True, order=0) > 0.5
        n = rm.sum(1); ok = n > 0.3 * n.max()
        if ok.sum() < 40: continue
        prof = r.sum(1)[ok] / n[ok]
        prof = prof - prof.mean()
        L = len(prof); f = np.fft.rfftfreq(L, d=DS * PX)          # cycles per mm
        P = np.abs(np.fft.rfft(prof * np.hanning(L))) ** 2
        # whiten: blobs give a smooth "red" spectrum; text gives a peak above that trend
        wide = (f >= 1 / 12.0) & (f <= 1 / 1.5)
        if wide.sum() < 8: continue
        lf, lp = np.log(f[wide]), np.log(P[wide] + 1e-12)
        res = lp - np.polyval(np.polyfit(lf, lp, 2), lf)
        fb = f[wide]; band = (fb >= 1 / PITCH_MM[1]) & (fb <= 1 / PITCH_MM[0])
        if band.sum() < 3: continue
        k = np.argmax(res[band]); s = float(np.exp(res[band][k]))
        if s > best[0]: best = (s, th, float(1 / fb[band][k]))
    if best[0] == 0: return np.nan, np.nan, np.nan   # piece too small to hold ~3 lines in any direction
    return best


if __name__ == "__main__":
    import os
    print(f"{'fwd':>6} {'rev':>6} {'f/r':>5}  theta  pitch  map")
    for path in sys.argv[1:]:
        if path.endswith("_reverse.tif"): continue
        s, th, pitch = row_score(load(path))
        rp = path[:-4] + "_reverse.tif"
        sr = row_score(load(rp))[0] if os.path.exists(rp) else np.nan
        print(f"{s:6.1f} {sr:6.1f} {s / max(sr, 1e-3):5.1f}  {th:5d} {pitch:5.1f}  {os.path.basename(path)}")
