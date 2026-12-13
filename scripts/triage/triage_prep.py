"""Step 1-2 of triage: pick pieces (score > MIN and >= RATIO x scrambled), export their stacks, pad 2 layers, write OME-zarr.
usage: triage_prep.py SCROLL SCAN UNIT OUTDIR K [OFFSET] [null]
  default: pieces keep[OFFSET:OFFSET+K]
  null:    a fixed random sample (seed 0) of low-score pieces (best <= 0.02), to measure the
           false-alarm rate of the depth-reversal test; sample[OFFSET:OFFSET+K]"""
import json, struct, sys
from pathlib import Path
import numpy as np, zstandard
SCROLL, SCAN, UNIT, OUT, K = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]), int(sys.argv[5])
OFF = int(sys.argv[6]) if len(sys.argv) > 6 else 0
NULL = len(sys.argv) > 7 and sys.argv[7] == "null"
MIN, RATIO = 0.05, 3.0
HX = Path.home() / "vesuvius-project/external/HerculeX/data/outputs"
F = HX / f"unwrapping/level/{SCROLL}/{SCAN}/faces/level-0/{UNIT}"
ST = HX / f"stacks/level/{SCROLL}/{SCAN}/mesh-bridged-8-smoothed-1.5/{UNIT}"
OUT.mkdir(parents=True, exist_ok=True)
rows = []
for f in F.glob("piece-*-taught-side.json"):
    d = json.loads(f.read_text()); pid = int(f.name.split("-")[1])
    best = max(d.get("near", 0), d.get("far", 0)); scr = d.get("scrambled")
    rows.append((best, scr, pid, d.get("written"), "far" if d.get("far", 0) > d.get("near", 0) else "near"))
rows.sort(key=lambda r: (r[0], r[2]), reverse=True)
keep = [r for r in rows if r[0] > MIN and (r[1] is None or r[0] >= RATIO * r[1])]
print(f"{UNIT}: {len(rows)} pieces, {sum(r[0] > MIN for r in rows)} above {MIN}, {len(keep)} pass scrambled x{RATIO}")
print("dropped by scrambled control:", [(r[2], round(r[0], 3), round(r[1], 3)) for r in rows if r[0] > MIN and r not in keep][:15])
sel = []
if NULL:
    low = sorted([r for r in rows if r[0] <= 0.02], key=lambda r: r[2])
    keep = [low[i] for i in np.random.default_rng(0).permutation(len(low))]
    print(f"null sample: {len(low)} pieces with best <= 0.02")
for best, scr, pid, written, bestface in keep[OFF:OFF + K]:
    raw = (ST / f"piece-{pid:04d}.zst").read_bytes(); shape = struct.unpack_from("III", raw)
    a = np.frombuffer(zstandard.ZstdDecompressor().decompress(memoryview(raw)[12:], max_output_size=int(np.prod(shape))), np.uint8).reshape(shape)
    np.save(OUT / f"piece-{pid:04d}.npy", a)
    p = np.concatenate([a[:1], a[:1], a, a[-1:], a[-1:]])
    Z = OUT / f"piece-{pid:04d}-pad2.zarr"; Z.mkdir(exist_ok=True)
    (Z / ".zgroup").write_text(json.dumps({"zarr_format": 2})); ds = []; lvl = p; C = 128
    for L in range(4):
        o = Z / str(L); o.mkdir(exist_ok=True); z, h, w = lvl.shape
        (o / ".zarray").write_text(json.dumps({"zarr_format": 2, "shape": [z, h, w], "chunks": [z, C, C], "dtype": "|u1",
            "compressor": None, "fill_value": 0, "order": "C", "filters": None, "dimension_separator": "/"}))
        for i in range(0, h, C):
            for j in range(0, w, C):
                blk = np.zeros((z, C, C), np.uint8); t = lvl[:, i:i + C, j:j + C]; blk[:, :t.shape[1], :t.shape[2]] = t
                fp = o / "0" / str(i // C) / str(j // C); fp.parent.mkdir(parents=True, exist_ok=True); fp.write_bytes(blk.tobytes())
        s = 9.362 * 2 ** L
        ds.append({"path": str(L), "coordinateTransformations": [{"type": "scale", "scale": [9.362, s, s]}, {"type": "translation", "translation": [0.0, 0.0, 0.0]}]})
        h2, w2 = h // 2 * 2, w // 2 * 2
        lvl = lvl[:, :h2, :w2].reshape(z, h2 // 2, 2, w2 // 2, 2).mean((2, 4)).astype(np.uint8)
    (Z / ".zattrs").write_text(json.dumps({"multiscales": [{"axes": [{"name": n, "type": "space", "unit": "micrometer"} for n in "zyx"],
        "datasets": ds, "name": f"piece-{pid}", "version": "0.4"}]}))
    sel.append({"piece": pid, "best": round(best, 4), "scrambled": scr, "written": written, "best_face": bestface})
(OUT / "selected.json").write_text(json.dumps(sel, indent=1)); print("selected", [s["piece"] for s in sel])
