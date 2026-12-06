#!/bin/bash
# usage: triage_band.sh UNIT  (PHerc0846A, scan 20250728152254)
export PATH="$HOME/.local/bin:$PATH"; export TMPDIR=$HOME/tmp-build; mkdir -p $TMPDIR
U=$1; P=~/vesuvius-project; O=$P/hx0846a_triage/$U; SP=$(cd "$(dirname "$0")" && pwd)
cd $P/external/HerculeX && ./runtime/python/bin/python -I $SP/triage_prep.py PHerc0846A 20250728152254 $U $O 8 || exit 1
cd $P/villa/vesuvius
for Z in $O/piece-*-pad2.zarr; do
  p=$(basename $Z -pad2.zarr); p=${p#piece-}; f=$O/${p}_argus3_L2.tif
  [ -f ${f%.tif}_reverse.tif ] && continue
  uv run --extra models python $P/scripts/infer_fp32.py "$Z" $P/checkpoints/argus-v3/argus-v3.pth $f \
    --overlap 0.5 --blend-mode hann --batch-size 2 --num-workers 2 --amp-dtype default --no-compile \
    --layer-start 2 --layer-end 19 --direction both > ${f%.tif}.log 2>&1 || echo "argus fail $p"
done
uv run --extra models python $SP/triage_eval.py $O 2>&1 | grep -v -i warn
