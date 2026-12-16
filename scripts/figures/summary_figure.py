"""Results summary figure (numbers only, no ink images of eligible scrolls).

Values are copied from the run logs described in docs/02, docs/04 and docs/06;
the extended triage (160 more pieces) is read from argus_reversal_extended.csv.
Usage: python summary_figure.py figures/summary_results.png
"""
import csv, os, sys
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

BLUE, ORANGE, GREY, INK, INK2, GRID = "#2a78d6", "#eb6834", "#9a9893", "#0b0b0b", "#52514e", "#e6e5e1"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": GREY,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})

# (a) surface examined per scroll, cm^2
surface = [("PHerc. 0800\n6 public segments", 9.2), ("PHerc. 1545\n1 HerculeX band", 470.6),
           ("PHerc. 0846A\n3 HerculeX bands", 2187.0)]

# (b) PHerc. 0846A triage funnel (three bands)
funnel = [("Pieces read (Reader v3)", 5281), ("Score > 0.05", 215), ("Scrambled control (×3)", 184),
          ("Argus v3, both depth orders", 184), ("Pass depth-reversal test", 47),
          ("Rows / letters by eye", 0)]

# (c) Argus v3 share of pixels > 0.5, correct vs reversed depth order:
# (piece, fwd, rev, r(fwd, rev) after blur, verdict)
pieces = [(102, .593, .080, .40), (253, .085, .584, .22), (178, .441, .094, .44), (138, .275, .066, .24),
          (43, .164, .059, .53), (220, .212, .167, .33), (230, .044, .344, .41), (201, .027, .226, .46),
          (115, .229, .225, .78), (228, .067, .476, .49), (169, .036, .280, .15), (164, .165, .202, .36),
          (78, .094, .358, .24), (67, .344, .237, .63), (24, .131, .088, .24), (111, .208, .403, .44),
          # band 3 (band-0018-0024)
          (2000026, .622, .167, .15), (188, .421, .321, .19), (5, .081, .195, -.15), (130, .401, .043, .29),
          (1000075, .264, .116, .15), (1000083, .307, .037, .01), (235, .250, .360, -.09), (67, .441, .245, .33)]
# extended triage: all remaining pieces that pass the scrambled control
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "argus_reversal_extended.csv")) as fh:
    ext = list(csv.DictReader(fh))
keep = lambda f, r, c: f >= 2 * r and c < 0.3 and f >= 0.01   # rule of triage_eval.py
pieces = [(p, f, r, c, keep(f, r, c)) for p, f, r, c in pieces]
# extended pieces: use the verdict computed on unrounded values (one piece sits at ratio 2.0)
pieces += [(int(r["piece"]), float(r["argus_fwd_frac"]), float(r["argus_rev_frac"]), float(r["r_fwd_rev"]), r["verdict"] == "KEEP") for r in ext]

# null sample: random low-score pieces (Reader <= 0.02), to measure the test's false-alarm rate
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "argus_reversal_null.csv")) as fh:
    null = [(float(r["argus_fwd_frac"]), float(r["argus_rev_frac"]), r["verdict"] == "KEEP") for r in csv.DictReader(fh)]

fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), layout="constrained", gridspec_kw={"width_ratios": [1, 1.25, 1.05]})
fig.patch.set_facecolor("white")

ax = axes[0]
names, vals = zip(*surface)
ax.barh(range(3), vals, color=BLUE, height=0.55)
for i, v in enumerate(vals):
    ax.text(v + 25, i, f"{v:,.0f} cm²" if v > 20 else f"{v} cm²", va="center", color=INK, fontsize=9)
ax.set_yticks(range(3), names); ax.invert_yaxis(); ax.set_xlim(0, 2700)
ax.set_xlabel("Surface examined (cm²)"); ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.set_title("a  Surface examined, by scroll", loc="left", color=INK, fontweight="bold")

ax = axes[1]
labels, n = zip(*funnel)
shown = [max(x, 0.6) for x in n]
ax.barh(range(len(n)), shown, color=[BLUE] * 5 + [ORANGE], height=0.55, log=True)
for i, x in enumerate(n):
    ax.text(shown[i] * 1.25, i, f"{x:,}", va="center", color=INK, fontsize=9)
ax.set_yticks(range(len(n)), labels); ax.invert_yaxis(); ax.set_xlim(0.5, 30000)
ax.set_xlabel("Number of pieces (log scale)"); ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
ax.set_title("b  PHerc. 0846A: automatic triage", loc="left", color=INK, fontweight="bold")

ax = axes[2]
ax.plot([0, .7], [0, .7], color=GREY, lw=1, ls="--")
ax.fill_between([0, .7], [0, 0], [0, .35], color=BLUE, alpha=.08, lw=0)
ax.text(.69, .36, "shaded:\nforward ≥ 2 × reversed", ha="right", va="bottom", color=INK2, fontsize=8)
ax.text(.02, .68, "signal survives reversal\n→ CT structure, not ink", ha="left", va="top", color=INK2, fontsize=8)
for pid, f, r, c, k in pieces:
    if k:
        ax.scatter(f, r, s=60, marker="*", color=ORANGE, edgecolor="white", lw=.8, zorder=3)
    elif f >= 2 * r:
        ax.scatter(f, r, s=22, marker="^", color=BLUE, edgecolor="white", lw=.8, zorder=3)
    else:
        ax.scatter(f, r, s=22, marker="o", color=GREY, edgecolor="white", lw=.8, zorder=3)
for f, r, k in null:
    ax.scatter(min(f, .69), min(r, .69), s=26, marker="x", color=INK, lw=.9, zorder=4)
ax.set_xlim(0, .7); ax.set_ylim(0, .7)
ax.set_xlabel("Share of 'ink' pixels, correct depth order"); ax.set_ylabel("… reversed depth order")
ax.set_title(f"c  Depth-reversal test ({len(pieces)} pieces)", loc="left", color=INK, fontweight="bold")
ax.legend(handles=[Line2D([], [], marker="o", ls="", color=GREY, label="fails: reversed ≥ half of forward"),
                   Line2D([], [], marker="^", ls="", color=BLUE, label="fails: forward ≥ 2× reversed, but maps alike (r ≥ 0.3)"),
                   Line2D([], [], marker="*", ls="", color=ORANGE, ms=11, label=f"passes both ({sum(p[4] for p in pieces)} of {len(pieces)}): blobs, no rows by eye"),
                   Line2D([], [], marker="x", ls="", color=INK, label=f"blank pieces, null sample ({sum(k for *_, k in null)} of {len(null)} pass)")],
          loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1, fontsize=8, frameon=False)

fig.savefig(sys.argv[1], dpi=170, facecolor="white")
print("saved", sys.argv[1])
