"""Run a HerculeX pipeline stage with the --band shifted by HX_BAND_OFFSET brick rows (HerculeX itself only does the central band)."""
import os, runpy, sys
sys.path.insert(0, os.getcwd())
import unwrapping.detection.detect_nodes as dn
OFF = float(os.environ.get("HX_BAND_OFFSET", "0"))
_orig = dn.central_row
def shifted(row, level):
    c = _orig(row, level)
    if c is None:
        c = -(-dn.level_shape(row, level)[0] // 128) / 2
    print(f"[offset band] central row {c:.1f} -> {c + OFF:.1f}", flush=True)
    return c + OFF
dn.central_row = shifted
sys.argv = ["runner.pipeline"] + sys.argv[1:]
runpy.run_module("runner.pipeline", run_name="__main__", alter_sys=True)
