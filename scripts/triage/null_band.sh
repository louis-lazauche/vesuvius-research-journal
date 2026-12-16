#!/bin/bash
# False-alarm rate of the depth-reversal test: run it on N random LOW-score pieces of a band
# (Reader best <= 0.02, i.e. pieces where the ink model sees almost nothing).
# Batches of 10; stacks deleted after each batch, so the disk footprint stays below ~2 GB.
# usage: null_band.sh UNIT [N=30] [START=0]   pieces START..N-1 of the fixed random order
export PATH="$HOME/.local/bin:$PATH"; export TMPDIR=$HOME/tmp-build; mkdir -p $TMPDIR
U=$1; N=${2:-30}; START=${3:-0}; P=~/vesuvius-project; O=$P/hx0846a_null/$U; SP=$(cd "$(dirname "$0")" && pwd)
mkdir -p $O/batches
for ((OFF=START; OFF<N; OFF+=10)); do
  cd $P/external/HerculeX
  ./runtime/python/bin/python -I $SP/triage_prep.py PHerc0846A 20250728152254 $U $O 10 $OFF null > $O/batches/prep_$OFF.txt || exit 1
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
  rm -rf $O/piece-*-pad2.zarr $O/piece-*.npy
  echo "batch $OFF done, free $(df -h / | awk 'NR==2{print $4}')"
done
echo "NULL DONE $U"
