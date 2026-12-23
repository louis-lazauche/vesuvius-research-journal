# 6. Lessons and next steps

## Where things stand

| Scroll | Surface examined | Models | Result |
|---|---|---|---|
| PHerc. 0800 | 9.2 cm² (6 public segments) | ink_9um ensemble, Reader v3, Argus v3, Studio | No letters; responses follow cracks and seams |
| PHerc. 1545 | 471 cm² (one HerculeX band); top-10 pieces inspected | Reader v3 (all pieces), Studio (2 pieces) | No letters; negative confirmed by a format control |
| PHerc. 0846A | Three HerculeX bands at 9.4 µm: 5,281 pieces, about 2,190 cm² | Reader v3 (all pieces), Argus v3 depth-reversal test (all 184 candidates), Studio (3 pieces) | No letters; 47 of 184 candidates survive the automatic tests, and all show blobs, not rows |

## What happened on the first PHerc. 0846A run

HerculeX picks a CT volume automatically. For PHerc. 0846A it chose a **2.4 µm** scan instead of the 9.4 µm one. At that resolution, one band meant about 66 GB of CT bricks, which filled the laptop disk and stopped the run silently, before any piece was flattened. Lesson: pin the scan volume explicitly and check disk headroom before an overnight run. The rerun forced the 9.4 µm volume, the same resolution as the controls.

## PHerc. 0846A at 9.4 µm: a screened negative

Three adjacent bands were unwrapped and read: 1,410 pieces (665 cm²), 1,740 pieces (536 cm²) and 2,131 pieces (986 cm²). Reader v3 scores were higher than on PHerc. 1545 (best piece 0.48; 57, 24 and 134 pieces above 0.05), so a high score alone could not be trusted. I turned the lessons of the earlier steps into an **automatic triage** that runs before any visual inspection.

1. **Scrambled-texture control.** Each piece is also read on a phase-randomised copy of its CT stack (same texture spectrum, no spatial structure). A piece is kept only if its score is at least 3 times the scrambled score. This removed 31 of 215 candidates, including the piece that looked best by eye (piece 146: ratio 1.9).
2. **Depth-reversal test with a second model** (not an independent one, see the correction below). The top 8 survivors of each band are re-read with Argus v3, once in the correct depth order and once reversed. A piece is kept only if the forward signal is at least 2 times the reversed one *and* the two maps are not alike (blurred correlation < 0.3). On the PHerc. 0139 control, most text tiles of piece size pass this test (about 80 %, measured later, see below).
3. **Visual check** of the survivors: rows with dark interline gaps, letter-sized strokes.

| Band | Pieces read | Above 0.05 | Pass scrambled control | Argus-tested | Pass reversal test |
|---|---|---|---|---|---|
| band-0024-0030 | 1,410 | 57 | 48 | 8 | 1 |
| band-0030-0036 | 1,740 | 24 | 22 | 8 | 0 |
| band-0018-0024 | 2,131 | 134 | 114 | 8 | 4 |
| **Total** | **5,281** | **215** | **184** | **24** | **5** |

Most rejected pieces failed in the same way: the signal was as strong or stronger with the depth order **reversed**, so it comes from the CT structure, not from ink on one face. The five survivors (piece 138 in the first band; pieces 130, 2000026, 1000075 and 1000083 in the third, forward/reverse ratios 2.3 to 9.3) all show large diffuse blobs with no rows and no interline gaps. I classify them as weak, probably non-ink responses.

The third band was read after the prize deadline. Its first run stopped when the laptop disk filled up (the CT brick cache of each band is 13–26 GB); clearing the caches of the two finished bands fixed it. The triage of this band also exposed a bug in my script: it truncated piece IDs to four digits, and this band has seven-digit IDs. Three of the eight Argus results came back "missing", which made the bug visible. After the fix all eight were evaluated. The first two bands were not affected: all their tested pieces have IDs below 300.

### Extended triage: every candidate, not only the top 8

In the first pass, only the best 8 candidates per band went to the Argus depth-reversal test (24 of 184). After the deadline I ran the test on **all 184** candidates that pass the scrambled control. To fit in the remaining disk space, pieces were processed in batches of 10 and their intermediate stacks deleted after each batch (`scripts/triage/triage_all.sh`). The numbers for the 160 added pieces (42 pass) are in `scripts/figures/argus_reversal_extended.csv`; those of the first 24 (5 pass) are listed in `scripts/figures/summary_figure.py`.

| Band | Argus-tested | Pass reversal test |
|---|---|---|
| band-0030-0036 | 22 | 0 |
| band-0024-0030 | 48 | 8 |
| band-0018-0024 | 114 | 39 |
| **Total** | **184** | **47** |

All 47 survivors were inspected by eye (CT | forward | reversed panels). None shows letter-shaped strokes in rows. They show large patches, scattered blobs, and in a few cases horizontal streaks that follow the fibre direction or cracks visible in the CT.

The pass rate depends strongly on the band: 0 % in one, 17 % in another, 34 % in the third. Real ink would not be expected to cluster by band like this. A more likely cause is a band-wide geometric asymmetry, for example a systematic offset of the HerculeX surface towards one side of the sheet in that band. **Lesson: the depth-reversal test is necessary but not sufficient.** Its false-alarm rate should be calibrated per band, for example on pieces with a low Reader score, before it is trusted.

### Calibrating the reversal test: false-alarm rate on blank pieces

To check the band effect, I ran the same Argus depth-reversal test on a **null sample**: 100 pieces per band drawn at random (fixed seed) among pieces where Reader v3 sees almost nothing (score ≤ 0.02). Pieces too small for the test (mask < 10⁵ px) were skipped, which left 186 pieces (`scripts/triage/null_band.sh`, numbers in `scripts/figures/argus_reversal_null.csv`).

| Band | Candidates that pass | Low-score pieces that pass | Fisher p |
|---|---|---|---|
| band-0030-0036 | 0 / 22 (0 %) | 7 / 52 (13 %) | 0.10 |
| band-0024-0030 | 8 / 48 (17 %) | 15 / 70 (21 %) | 0.64 |
| band-0018-0024 | 39 / 114 (34 %) | 14 / 64 (22 %) | 0.09 |
| **All** | **47 / 184 (26 %)** | **36 / 186 (19 %)** | **0.17** |

The sample was built in two steps. The first 40 draws per band gave 13 / 63 (21 %, p = 0.50). I then added 60 draws per band, a number fixed before looking at the new results, which gave 23 / 123 (19 %).

About one blank piece in five passes the test. The candidates pass slightly more often, but the difference is not significant overall or in any band. In band-0018-0024 the gap is in favour of the candidates (34 % vs 22 %); in the two other bands it goes the other way. So most of the 47 survivors are what chance predicts, and the test, as configured, gives no significant evidence of ink on this scroll.

The null pieces are smaller than the candidates (median usable area 0.32 vs 1.75 million px), which could bias the comparison. It does not seem to: in a logistic regression with band and log-area, being a candidate does not significantly raise the odds of passing (odds ratio 1.15, 95 % interval 0.56–2.38), and area has no clear effect (p = 0.91).

### The other half: does the test detect real text?

**Correction.** Earlier versions of this page said that real ink passes the Argus reversal test on the PHerc. 0139 control. I had checked the reversal there with Reader v3 and the ink_9um model, but had never run Argus v3 on it. I have now done so: segment w035, the same criteria, cut into half-overlapping tiles of the size of a HerculeX piece (`scripts/triage/reversal_control.py`).

| Tile size | Window starts at layer 3 | Layer 5 (nearly centred) | Layer 7 | Layer 5, fwd/rev swapped |
|---|---|---|---|---|
| 600 px (6 mm) | 107 / 188 (57 %) | 128 / 188 (68 %) | 128 / 188 (68 %) | 10 / 188 (5 %) |
| 1000 px (9 mm) | 54 / 76 (71 %) | 63 / 76 (83 %) | 66 / 76 (87 %) | 2 / 76 (3 %) |
| 1700 px (16 mm, typical candidate) | 17 / 22 (77 %) | 18 / 22 (82 %) | 18 / 22 (82 %) | 0 / 22 |
| 2100 px (20 mm) | 10 / 12 (83 %) | 11 / 12 (92 %) | 12 / 12 (100 %) | 0 / 12 |

The claim holds, and now it is measured. At piece size the test keeps about 80 % of text tiles, against 26 % of the PHerc. 0846A candidates and 19 % of the blank pieces.

How far this goes:

- The 80 % is optimistic. PHerc. 0139 is in the training data of some of these models, its surface is cleaner than an automatic HerculeX surface, and overlapping tiles are not independent.
- "Consistent with chance" is not "no ink". Assuming 82 % detection, and weighting the blank pieces by band, the estimated share of candidates with detectable ink is 8 %, with a 95 % interval from below 0 % to 21 %. If the real detection rate on this scroll were only 60 %, the upper end would be 32 %. Tripling the null sample moved the upper end only from 24 % to 21 %, because the number of candidates is now a limit too. The statistics alone cannot exclude a few real ones. The visual check found no rows or letters in the 47 survivors; the 137 rejected candidates were inspected afterwards (next section).

**Lesson:** check that a control was run with the same model as the test before quoting it. And a null test is only informative once its own false-alarm rate is measured on material where the answer is known to be "no". This costs one hour of GPU and should come before reading any survivor.

### Blind visual check of the 137 rejected candidates

The reversal test misses about one text tile in five, so a good piece could have been rejected. All 137 rejected candidates were inspected on their Argus forward map (`scripts/triage/blind_sheets.py`). Ten text tiles of the PHerc. 0139 control, cut with the outlines of real candidates, were mixed in at random positions. The calls were written down before opening the key. The reader was the AI assistant I work with, not a papyrologist.

| | Called "text" | Called "unclear" | Called "no text" |
|---|---|---|---|
| Hidden control tiles (10) | 8 | 1 | 1 |
| Rejected candidates (137) | 0 | 5 | 132 |

No candidate shows rows or readable letters. Of the five unclear pieces, one response sits on a bright mineral deposit, and two follow fibres and cracks. The other two have a few isolated stroke-like shapes without rows. Both were re-read with more models: Studio responds about as much in both depth orders on one piece (0.22 vs 0.24 of pixels above 0.5) and unevenly on the other (0.11 vs 0.20); it marks part of the same strokes; ink_9um shows only weak, scattered peaks. They stay unresolved and are not evidence of ink. The 2.4 µm scan of this scroll cannot settle them (next section).

Limits: one reader, one model map, and a control whose text is cleaner than what an unread scroll may give. Two of ten known text tiles were not recognised, so damaged or very short text could be missed.

### Which candidates does the 2.4 µm scan cover?

An earlier version of this page said the 2.4 µm scan (77 keV) could settle the two unresolved pieces. I checked before downloading anything large: it cannot. The scan is only 36 mm high, against 131 mm for the 9.4 µm volume, and no transform between the two is published. I matched the cross-section area of the scroll along its height, on strongly reduced copies of both volumes. The profiles agree in one orientation only (r = 0.998, against 0.77 with the scan flipped). The 2.4 µm scan covers heights 17.6 to 54 mm of the 9.4 µm volume.

| Band | Height | Survivors at least half covered | Rejected candidates at least half covered |
|---|---|---|---|
| band-0018-0024 | 43–57 mm | 35 of 39 | 70 of 75 |
| band-0024-0030 | 58–72 mm | 0 of 8 | 0 of 40 |
| band-0030-0036 | 72–86 mm | 0 | 0 of 22 |

The two unresolved pieces are in the last two bands, outside the scan. But most survivors of the test are inside it. This gives a check that does not depend on the models agreeing: the two scans were taken separately, at different energies. Real ink should appear at the same place in both; scan noise should not. The next section does it for two pieces.

### Do the responses repeat in the second scan?

**Selection, fixed in advance:** survivors of band-0018-0024 more than 95 % inside the 2.4 µm scan (10 pieces), taken in order of Reader score. I planned five and stopped at two, because of a 3 GB download limit; 1.2 GB of it was lost to a bug of mine (below).

**Alignment.** A rigid transform was fitted on the reduced volumes, then refined per piece on CT texture only, without any ink model. The two CT renderings of the same surface correlate at 0.90 and 0.86, and the match drops to about 0.2 when the surface is moved by three layers. The 2.4 µm scan was read at 9.6 µm (its level 2), so this tests a second scan, not a finer resolution.

| Blurred-map correlation between the two scans | Piece A | Piece B |
|---|---|---|
| Argus v3, correct depth order | 0.91 | 0.91 |
| Argus v3, reversed | 0.70 | 0.66 |
| ink_9um, correct depth order | 0.72 | 0.67 |
| ink_9um, reversed | 0.65 | 0.46 |
| Highest of the four rows after shifting one map by 3–5 mm | 0.26 | 0.36 |

- The responses are **not scan noise**. They come from something physical in the sheet, seen at both 113 and 77 keV.
- This is **not evidence of ink** either. The reversed maps repeat too, and there the models have no ink to read as they learned it. Fibres, cracks and density changes repeat just as ink would.
- On both pieces Argus marks 45–53 % of the area in large patches. Real text covers about 9 %, in rows. No rows are visible in either scan.

So repeating across scans is necessary for ink but not sufficient, like the depth reversal. It also makes an earlier phrase more precise: the survivors are "what chance predicts" compared with blank pieces, but the individual responses are not random.

**The bug:** my first rendering ignored the margin that HerculeX adds around each piece, which shifted the image. The texture check showed it at once (correlation 0.12 instead of 0.9). Lesson: test the geometry on one small patch before downloading the full data.

### Correction: Reader and Argus are not independent

I described Argus v3 as a check of Reader v3 by a second architecture. Their maps are in fact nearly the same. On the control, the blurred maps correlate at r = 0.94 in the correct order and still at 0.83 in the reversed order, where there is no text to agree on. On the two pieces above, the values are 0.91–0.94 and 0.89. The official ink_9um model is more distinct: 0.59 and 0.26 against Argus on the control.

Two consequences:

- Agreement between Reader and Argus adds almost no evidence.
- Candidates were selected for a high Reader score, so they start with a stronger Argus response than blank pieces. This alone could explain why they pass slightly more often (26 % vs 19 %).

**Lesson:** measure how much two models agree on reversed input before counting them as two opinions.

### A row detector, and why it does not work at piece scale

The visual check looks for rows of letters with regular gaps between lines. I tried to turn this into a number (`scripts/triage/row_score.py`): project the ink map along every direction and look for a periodic peak at a line pitch of 3–6.5 mm, above the smooth background spectrum.

- On a whole segment of the control scroll PHerc. 0139, it works. Real text scores 30–34 with a pitch of 4.5–4.7 mm, and the reversed map scores 10–12.
- At the size of a HerculeX piece, it does not. I cut the control map into tiles of 15 mm (`row_control.py`). At a threshold of 10, it finds 27 % of the text tiles but also flags 13 % of the reversed tiles. At 19 mm the two distributions overlap completely.

A 1.5–2 cm piece holds only about three lines of text, which is too few for a reliable periodicity. So the row detector was **not** used as a filter. It becomes useful only once pieces are joined into surfaces several centimetres wide, which HerculeX does not yet do on this scroll (0 joints).

**What this adds:** the triage turns a manual, subjective inspection into two numerical tests that can be checked against a known positive. Its first pass cut 215 candidates down to 5 in about 45 minutes of GPU time; the extended pass over all 184 took about 2.5 hours, instead of a night of looking at images. CT images of this eligible scroll are kept private, so no figures are shown here.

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
3. If nothing appears: unwrap further bands, which costs about one night of laptop GPU per band, and move down the DINO ranking. (Status: three bands of PHerc. 0846A screened with no letters; see above.)

## What I would do differently

- Run the target-selection step (DINO) **before** investing in the first scroll, not after.
- Write the positive control into the pipeline from day one, as an automatic test, rather than adding it after each surprise.
- Keep a dated log of decisions from the start, which this repository now is.
