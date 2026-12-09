"""Row test on every Argus-tested piece of a band: row score forward vs reversed, inside the papyrus mask.

The mask comes from the HerculeX CT stack (all layers non-zero, eroded by 48 px, as in triage_eval.py),
so that the edges of the piece and the padding cannot create fake "lines".
usage: row_triage.py BANDDIR UNIT   (needs zstandard: uv run --with zstandard ...)
"""
import glob, json, os, struct, sys
from pathlib import Path
import numpy as np, tifffile, zstandard
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from row_score import row_score, load

O, UNIT = Path(sys.argv[1]), sys.argv[2]
ST = Path.home() / f"vesuvius-project/external/HerculeX/data/outputs/stacks/level/PHerc0846A/20250728152254/mesh-bridged-8-smoothed-1.5/{UNIT}"
verdict = {}
for j in sorted(glob.glob(str(O / "batches/triage_*.json"))) + [str(O / "triage.json")]:
    for s in json.loads(Path(j).read_text()):
        if "verdict" in s: verdict.setdefault(s["piece"], s)
rows = []
for f in sorted(O.glob("*_argus3_L2.tif")):
    tag = f.name.split("_")[0]
    r = f.with_name(f.name[:-4] + "_reverse.tif")
    if not r.exists() or not tag.isdigit(): continue
    pid = int(tag); z = ST / f"piece-{pid:04d}.zst"
    if not z.exists(): continue
    raw = z.read_bytes(); shape = struct.unpack_from("III", raw)
    st = np.frombuffer(zstandard.ZstdDecompressor().decompress(memoryview(raw)[12:], max_output_size=int(np.prod(shape))), np.uint8).reshape(shape)
    m = ndi.binary_erosion((st > 0).all(0), iterations=48)
    fw, rv = load(f), load(r)
    h, w = min(m.shape[0], fw.shape[0]), min(m.shape[1], fw.shape[1])
    m, fw, rv = m[:h, :w], fw[:h, :w], rv[:h, :w]
    sf, th, pitch = row_score(fw, m); sr = row_score(rv, m)[0]
    v = verdict.get(pid, {})
    rows.append(dict(piece=pid, row_fwd=sf, row_rev=sr, theta=th, pitch_mm=pitch, area_px=int(m.sum()),
                     argus_fwd=v.get("fwd"), argus_rev=v.get("rev"), r_fr=v.get("r_fr"), reversal=v.get("verdict")))
    print(f"{pid:8d} row fwd {sf:6.1f} rev {sr:6.1f} pitch {pitch:4.1f} mm theta {th:3d}  reversal-test {v.get('verdict')}", flush=True)
(O / "rows.json").write_text(json.dumps(rows, indent=1))
