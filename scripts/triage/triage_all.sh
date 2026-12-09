#!/bin/bash
# Extended triage: Argus depth-reversal test on ALL pieces that pass the scrambled control,
# in batches of 10 so that the disk footprint stays small (zarr/npy deleted after each batch, kept for KEEP pieces).
# usage: triage_all.sh UNIT [START]   (START=8: the top 8 were already tested by triage_band.sh)
export PATH="$HOME/.local/bin:$PATH"; export TMPDIR=$HOME/tmp-build; mkdir -p $TMPDIR
U=$1; OFF=${2:-8}; P=~/vesuvius-project; O=$P/hx0846a_triage/$U; SP=$(cd "$(dirname "$0")" && pwd)
mkdir -p $O/batches
while true; do
  cd $P/external/HerculeX
  ./runtime/python/bin/python -I $SP/triage_prep.py PHerc0846A 20250728152254 $U $O 10 $OFF > $O/batches/prep_$OFF.txt || exit 1
  grep -q "selected \[\]" $O/batches/prep_$OFF.txt && break
  cd $P/villa/vesuvius
  for Z in $O/piece-*-pad2.zarr; do
    p=$(basename $Z -pad2.zarr); p=${p#piece-}; f=$O/${p}_argus3_L2.tif
    [ -f ${f%.tif}_reverse.tif ] && continue
    uv run --extra models python $P/scripts/infer_fp32.py "$Z" $P/checkpoints/argus-v3/argus-v3.pth $f \
      --overlap 0.5 --blend-mode hann --batch-size 2 --num-workers 2 --amp-dtype default --no-compile \
      --layer-start 2 --layer-end 19 --direction both > ${f%.tif}.log 2>&1 || echo "argus fail $p"
  done
  uv run --extra models python $SP/triage_eval.py $O 2>&1 | grep -v -i warn | tee $O/batches/eval_$OFF.txt
  cp $O/triage.json $O/batches/triage_$OFF.json
  # free disk: drop stacks of pieces that were not kept
  python3 - "$O" <<'PY'
import json, shutil, sys
from pathlib import Path
O = Path(sys.argv[1])
for s in json.loads((O / "triage.json").read_text()):
    if s.get("verdict") == "KEEP": continue
    p = s["piece"]; shutil.rmtree(O / f"piece-{p:04d}-pad2.zarr", ignore_errors=True)
    (O / f"piece-{p:04d}.npy").unlink(missing_ok=True)
PY
  OFF=$((OFF + 10)); echo "batch done, next offset $OFF, free $(df -h / | awk 'NR==2{print $4}')"
done
echo "ALL BATCHES DONE $U"
