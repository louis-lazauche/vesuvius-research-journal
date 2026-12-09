"""Calibrate the row detector at piece scale on the PHerc. 0139 control (known text).

The control ink map is cut into square tiles of the size of a HerculeX piece. Each tile is scored
with the map in the correct depth order and in the reversed order. This gives, at the same scale
as the candidates, the detection rate on real text (forward) and the false-alarm rate (reversed).
usage: row_control.py FWD.tif TILE_PX [THRESH ...]
"""
import sys
import numpy as np
from row_score import row_score, load

fw = load(sys.argv[1]); rv = load(sys.argv[1][:-4] + "_reverse.tif")
T = int(sys.argv[2]); TH = [float(x) for x in sys.argv[3:]] or [10, 15, 20]
h, w = min(fw.shape[0], rv.shape[0]), min(fw.shape[1], rv.shape[1])
F, R = [], []
for i in range(0, h - T + 1, T // 2):
    for j in range(0, w - T + 1, T // 2):
        m = fw[i:i + T, j:j + T] > 0
        if m.mean() < 0.8: continue
        F.append(row_score(fw[i:i + T, j:j + T], m)[0]); R.append(row_score(rv[i:i + T, j:j + T], m)[0])
F, R = np.array(F), np.array(R)
print(f"map {fw.shape}, tile {T} px ({T * 9.362e-3:.1f} mm), {len(F)} tiles")
print(f"forward  median {np.nanmedian(F):5.1f}  p10 {np.nanpercentile(F, 10):5.1f}  p90 {np.nanpercentile(F, 90):5.1f}")
print(f"reversed median {np.nanmedian(R):5.1f}  p10 {np.nanpercentile(R, 10):5.1f}  p90 {np.nanpercentile(R, 90):5.1f}")
for t in TH:
    print(f"threshold {t:4.0f}: detects {np.mean(F >= t):5.0%} of text tiles, false alarms {np.mean(R >= t):5.0%} of reversed tiles")
