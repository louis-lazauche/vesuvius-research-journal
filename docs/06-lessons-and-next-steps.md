# 6. Lessons and next steps

## Where things stand

| Scroll | Surface examined | Models | Result |
|---|---|---|---|
| PHerc. 0800 | 9.2 cm² (6 public segments) | ink_9um ensemble, Reader v3, Argus v3, Studio | No letters; responses follow cracks and seams |
| PHerc. 1545 | 471 cm² (one HerculeX band); top-10 pieces inspected | Reader v3 (all pieces), Studio (2 pieces) | No letters; negative confirmed by a format control |
| PHerc. 0846A | Two HerculeX bands at 9.4 µm: 3,150 pieces, about 1,200 cm² | Reader v3 (all pieces), Argus v3 depth-reversal test (top 16), Studio (3 pieces) | No letters; 1 of 16 candidates survives the automatic tests, and it shows blobs, not rows |

## What happened on the first PHerc. 0846A run

HerculeX picks a CT volume automatically. For PHerc. 0846A it chose a **2.4 µm** scan instead of the 9.4 µm one. At that resolution, one band meant about 66 GB of CT bricks, which filled the laptop disk and stopped the run silently, before any piece was flattened. Lesson: pin the scan volume explicitly and check disk headroom before an overnight run. The rerun forced the 9.4 µm volume, the same resolution as the controls.

## PHerc. 0846A at 9.4 µm: a screened negative

Two adjacent bands were unwrapped and read: 1,410 pieces (665 cm²) and 1,740 pieces (536 cm²). Reader v3 scores were higher than on PHerc. 1545 (best piece 0.48; 57 and 24 pieces above 0.05), so a high score alone could not be trusted. I turned the lessons of the earlier steps into an **automatic triage** that runs before any visual inspection.

1. **Scrambled-texture control.** Each piece is also read on a phase-randomised copy of its CT stack (same texture spectrum, no spatial structure). A piece is kept only if its score is at least 3 times the scrambled score. This removed 11 of 81 candidates, including the piece that looked best by eye (piece 146: ratio 1.9).
2. **Depth-reversal test with a second architecture.** The top 8 survivors of each band are re-read with Argus v3, once in the correct depth order and once reversed. A piece is kept only if the forward signal is at least 2 times the reversed one *and* the two maps are not alike (blurred correlation < 0.3). On the PHerc. 0139 control, real ink passes this test easily.
3. **Visual check** of the survivors: rows with dark interline gaps, letter-sized strokes.

| Band | Pieces read | Above 0.05 | Pass scrambled control | Argus-tested | Pass reversal test |
|---|---|---|---|---|---|
| band-0024-0030 | 1,410 | 57 | 48 | 8 | 1 |
| band-0030-0036 | 1,740 | 24 | 22 | 8 | 0 |

Most rejected pieces failed in the same way: the signal was as strong or stronger with the depth order **reversed**, so it comes from the CT structure, not from ink on one face. The single survivor (piece 138, forward/reverse ratio 4.2) shows large blobs with no rows and no interline gaps, partly on the edge of the piece. I classify it as a weak, probably non-ink response.

A third band (2,131 pieces, 986 cm²) was unwrapped but not read before the prize deadline.

**What this adds:** the triage turns a manual, subjective inspection into two numerical tests that can be checked against a known positive. It cuts 81 candidates down to 1 in about 30 minutes of GPU time, instead of a night of looking at images. CT images of this eligible scroll are kept private, so no figures are shown here.

## Why PHerc. 0846A

- It ranks **first or third** in two of the four DINO variants.
- Another participant has reported a cluster of letters on PHerc. 0846 using HerculeX. This is unverified (community chat), but it is a concrete sign that the same tool chain can reveal ink there.

## Plan

1. Screen the PHerc. 0846A band with the method that is now validated:
   1. rank pieces by ink score;
   2. inspect them by eye;
   3. run Studio in the correct order;
   4. look for **rows with interline gaps**, not isolated blobs.
2. If a credible seed appears:
   1. build a clean ≥ 4 cm² surface around it;
   2. run the full control set: depth reversal, agreement across architectures, depth-shift tolerance, a pre-registered blank region;
   3. only then start **iterative pseudo-labelling**. This means a few very confident ink and non-ink labels taken from the scroll itself, a fine-tuned reader, and leave-one-zone-out so that no prediction is ever judged on a zone used for training (this is also a prize rule).
3. If nothing appears: unwrap further bands, which costs about one night of laptop GPU per band, and move down the DINO ranking. (Status: two bands of PHerc. 0846A screened with no letters; see above.)

## What I would do differently

- Run the target-selection step (DINO) **before** investing in the first scroll, not after.
- Write the positive control into the pipeline from day one, as an automatic test, rather than adding it after each surprise.
- Keep a dated log of decisions from the start, which this repository now is.
