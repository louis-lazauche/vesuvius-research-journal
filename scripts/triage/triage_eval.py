"""Step 3 of triage: Argus forward vs reverse per piece. On the control (w035) ~80% of piece-sized text tiles pass, see reversal_control.py."""
import json, sys
from pathlib import Path
import numpy as np, tifffile
from scipy import ndimage as ndi
OUT = Path(sys.argv[1]); sel = json.loads((OUT / "selected.json").read_text())
print(f"{'piece':>7} {'score':>6} {'scr':>6} {'fwd>0.5':>8} {'rev>0.5':>8} {'fwd/rev':>8} {'r(f,r)':>7}  verdict")
for s in sel:
    p = s["piece"]; f = OUT / f"{p:04d}_argus3_L2.tif"
    if not f.exists(): print(p, "missing"); continue
    st = np.load(OUT / f"piece-{p:04d}.npy", mmap_mode="r")
    m = ndi.binary_erosion((np.asarray(st) > 0).all(0), iterations=48)
    if m.sum() < 1e5: print(p, "too small"); continue
    fw = tifffile.imread(f).astype(np.float32) / 255; rv = tifffile.imread(OUT / f"{p:04d}_argus3_L2_reverse.tif").astype(np.float32) / 255
    a, b = (fw[m] > 0.5).mean(), (rv[m] > 0.5).mean()
    r = np.corrcoef(ndi.gaussian_filter(fw, 12)[m], ndi.gaussian_filter(rv, 12)[m])[0, 1]
    ratio = a / max(b, 1e-4)
    v = "KEEP" if (ratio >= 2 and r < 0.3 and a >= 0.01) else "drop"
    s.update(fwd=float(a), rev=float(b), r_fr=float(r), verdict=v)
    print(f"{p:7d} {s['best']:6.3f} {s['scrambled'] or 0:6.3f} {a:8.3f} {b:8.3f} {ratio:8.1f} {r:7.2f}  {v}")
(OUT / "triage.json").write_text(json.dumps(sel, indent=1))
