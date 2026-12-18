"""Render the closing iterations of the zero-relative-gap benchmarks."""

import argparse
import csv
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt


def plot(folder):
    with (folder / "history.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream)
                if float(r["tolerance"]) == 0 and int(r["iteration"]) >= 3]
    mpl.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "pmedian",
                         "font.family": "DejaVu Sans", "text.color": "#182e46"})
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.35))
    fig.subplots_adjust(left=.075, right=.97, top=.72, bottom=.18, wspace=.24)
    fig.text(.035, .89, "Closing the optimality gap", size=19, weight="bold")
    fig.text(.035, .815, "Relative gap from iteration 3 onward  ·  Dashed line marks the 0.5% stopping threshold",
             size=11, color="#475d73")
    cases = [("course-100", "100 scenarios  /  6 sites", 1.5),
             ("saved-20", "20 scenarios  /  20 sites", .75)]
    for ax, (case, title, top) in zip(axes, cases):
        ax.set_title(title, loc="left", size=12, weight="bold", pad=10)
        ax.axhline(.5, ls=(0, (4, 3)), color="#738394", lw=1.4)
        for method, label, color, marker in [("single", "Single-cut", "#2554a1", "o"),
                                              ("multi", "Multi-cut", "#b7441b", "D")]:
            data = [r for r in rows if r["case"] == case and r["method"] == method]
            x = [int(r["iteration"]) for r in data]
            y = [float(r["gap_pct"]) for r in data]
            ax.plot(x, y, color=color, lw=2.4, marker=marker, ms=6, label=label)
        last = max(int(r["iteration"]) for r in rows if r["case"] == case)
        ax.set_xticks(range(3, last + 1))
        ticks = [0, .5, 1, 1.5] if top > 1 else [0, .25, .5, .75]
        ax.set_yticks(ticks, [f"{v:g}%" for v in ticks])
        ax.set_ylim(-.05 * top, top)
        ax.set_xlabel("Benders iteration", labelpad=7)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, colors="#475d73")
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#e1e8ef")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper right",
               bbox_to_anchor=(.98, .985), frameon=False, ncol=2, fontsize=11)
    fig.savefig(folder / "convergence.svg", metadata={"Date": None})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    plot(parser.parse_args().output)
