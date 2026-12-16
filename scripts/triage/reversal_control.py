"""Detection rate of the Argus depth-reversal test on the PHerc. 0139 control (known text), at piece scale.

The control segment is cut into square tiles of the size of a HerculeX piece; each tile goes through exactly
the criteria of triage_eval.py (mask erosion, fwd/rev >= 2, r < 0.3, fwd >= 0.01). Tiles overlap by half,
so they are not independent: read the rates as estimates, not as n separate trials.
The "swapped" column applies the same rule with forward and reversed exchanged.
usage: reversal_control.py CONTROL.zarr FWD.tif [TILE_PX ...]   (FWD_reverse.tif must sit next to FWD.tif)
Needs `uv run --with zarr`.
"""
import sys
import numpy as np, tifffile, zarr
from scipy import ndimage as ndi

load = lambda f: tifffile.imread(f).astype(np.float32) / 255
fw, rv = load(sys.argv[2]), load(sys.argv[2][:-4] + "_reverse.tif")
valid = (np.asarray(zarr.open(sys.argv[1], mode="r")["0"]) > 0).all(0)
assert valid.shape == fw.shape == rv.shape, (valid.shape, fw.shape, rv.shape)


def test(f, r, m):
    a, b = (f[m] > 0.5).mean(), (r[m] > 0.5).mean()
    c = np.corrcoef(ndi.gaussian_filter(f, 12)[m], ndi.gaussian_filter(r, 12)[m])[0, 1]
    return a, b, c


ok = lambda a, b, c: a / max(b, 1e-4) >= 2 and c < 0.3 and a >= 0.01
whole = test(fw, rv, ndi.binary_erosion(valid, iterations=48))
print("whole segment: fwd %.3f  rev %.3f  r %.2f " % whole, "KEEP" if ok(*whole) else "drop")
for T in [int(t) for t in sys.argv[3:]] or [600, 1000, 1700, 2100]:
    rows = []
    for i in range(0, fw.shape[0] - T + 1, T // 2):
        for j in range(0, fw.shape[1] - T + 1, T // 2):
            s = np.s_[i:i + T, j:j + T]
            m = ndi.binary_erosion(valid[s], iterations=48)
            if valid[s].mean() < 0.8 or m.sum() < 1e5: continue
            rows.append(test(fw[s], rv[s], m))
    A = np.array(rows)
    if not len(A): print(f"tile {T}: none usable"); continue
    k = sum(ok(*x) for x in rows); sw = sum(ok(b, a, c) for a, b, c in rows)
    ratio = A[:, 0] / np.maximum(A[:, 1], 1e-4)
    print(f"tile {T} px ({T * 9.362e-3:.0f} mm): pass {k}/{len(A)} ({k / len(A):.0%}), swapped {sw}/{len(A)} | "
          f"ratio>=2 {np.mean(ratio >= 2):.0%}, r<0.3 {np.mean(A[:, 2] < 0.3):.0%}, fwd>=0.01 {np.mean(A[:, 0] >= .01):.0%} | "
          f"median fwd {np.median(A[:, 0]):.3f} rev {np.median(A[:, 1]):.3f} ratio {np.median(ratio):.1f} r {np.median(A[:, 2]):.2f}")
