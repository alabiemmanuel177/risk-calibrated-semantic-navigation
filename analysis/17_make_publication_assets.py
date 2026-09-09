#!/usr/bin/env python3
"""Create publication-only figures from frozen G7 outputs.

This script never modifies the confirmatory analysis directory.  It reads immutable
derived evidence and writes presentation assets under paper/figures so visual edits
cannot change the frozen hypothesis decisions.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "results/derived/confirmatory"
OUT = ROOT / "paper/figures"
sys.path.insert(0, str(ROOT / "src/semantic_perception"))

from semantic_perception.model import GaussianPixelModel, ensemble_predict  # noqa: E402
from semantic_perception.projection import pixel_risk  # noqa: E402

NAVY = "#102A43"
BLUE = "#147D92"
TEAL = "#2A9D8F"
AMBER = "#E9C46A"
ORANGE = "#F4A261"
RED = "#C94C4C"
GREY = "#627D98"
SYSTEM = {"S0": GREY, "S1": ORANGE, "S2": BLUE, "S3": TEAL}
CLASS_COLORS = ["#DDE7EA", "#263238", "#D95F59", "#E9C46A", "#55A6C8", "#8D6EAF"]


def style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10.5,
        "axes.titlesize": 12.5, "axes.labelsize": 10.5,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#9FB3C8", "axes.labelcolor": NAVY,
        "xtick.color": "#486581", "ytick.color": "#486581",
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white", "savefig.bbox": "tight",
        "pdf.fonttype": 42, "ps.fonttype": 42,
    })


def save(fig: plt.Figure, stem: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{stem}.png", dpi=300)
    fig.savefig(OUT / f"{stem}.pdf")
    plt.close(fig)


def reliability(h1: dict) -> None:
    data = h1["sets"]["balanced_replacement"]["reliability_15_bins"]
    fig, ax = plt.subplots(figsize=(6.5, 4.6))
    ax.plot([0, 1], [0, 1], color="#BCCCDC", lw=1.4, ls="--", label="Perfect calibration")
    for name, color, marker in [("raw", ORANGE, "o"), ("calibrated", BLUE, "s")]:
        x = np.asarray(data[name]["mean_confidence"])
        y = np.asarray(data[name]["accuracy"])
        n = np.asarray(data[name]["count"])
        keep = n > 0
        ax.plot(x[keep], y[keep], color=color, marker=marker, ms=4.5, lw=2,
                label=name.capitalize())
    ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Mean confidence", ylabel="Empirical accuracy",
           title="Temperature scaling improves calibration under shift")
    ax.legend(frameon=False, loc="upper left")
    ax.text(.98, .04, "17.70B evaluated pixels\nECE improvement: 0.0636",
            ha="right", va="bottom", transform=ax.transAxes, color=NAVY,
            bbox=dict(boxstyle="round,pad=.4", fc="#F0F7F7", ec="none"))
    save(fig, "fig3_reliability_publication")


def hypothesis_summary(h1: dict, nav: dict) -> None:
    b = nav["analysis_sets"]["balanced_replacement"]
    h2, h3, h4 = b["model"]["h2"], b["h3"], b["model"]["h4"]
    h1e = h1["sets"]["balanced_replacement"]["estimates"]["15"]
    rows = [
        ("H1  ECE improvement", h1e["ece_raw_minus_calibrated"], *h1e["ece_bootstrap_95_interval"], "supported"),
        ("H2  S3−S1 collision risk", h2["risk_difference_interval"][1], h2["risk_difference_interval"][0], h2["risk_difference_interval"][2], "unsupported"),
        ("H3  ratio of median SPL", h3["median_s3_s0_spl_ratio"], *h3["bootstrap_95_interval"], "unadjusted criterion met"),
        ("H4  S3−S2 severity slope", h4["slope_interval"][1], h4["slope_interval"][0], h4["slope_interval"][2], "unsupported"),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(12.2, 3.2))
    for ax, (label, est, lo, hi, decision) in zip(axes, rows):
        color = TEAL if decision == "supported" else (ORANGE if decision == "unadjusted criterion met" else RED)
        null = .9 if label.startswith("H3") else 0
        ax.axvline(null, color="#BCCCDC", ls="--", lw=1.2)
        ax.errorbar(est, 0, xerr=[[est-lo], [hi-est]], fmt="o", color=color,
                    lw=2.2, capsize=4, markersize=7)
        ax.set_yticks([])
        ax.set_title(label, loc="left", fontsize=10.5, pad=10)
        ax.set_xlabel(f"{est:.4f}\n{decision}", color=color, fontweight="bold")
        ax.grid(axis="x", color="#E6EEF3", lw=.8)
    fig.suptitle("Revised reporting: H3 interval criterion met; secondary FDR claim withdrawn",
                 x=.04, ha="left", fontsize=14, color=NAVY, fontweight="bold")
    fig.subplots_adjust(top=.72, wspace=.42)
    save(fig, "fig4_hypotheses_publication")


def family_collisions(episodes: pd.DataFrame) -> None:
    shifted = episodes[episodes.shift_family != "clean"]
    rates = shifted.groupby(["shift_family", "system_id"], observed=True).collision.mean().unstack()
    order = rates.mean(axis=1).sort_values().index
    rates = rates.loc[order]
    x = np.arange(len(rates)); width = .19
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for i, sid in enumerate(["S0", "S1", "S2", "S3"]):
        ax.bar(x + (i-1.5)*width, 100*rates[sid], width, color=SYSTEM[sid], label=sid)
    ax.set_xticks(x, [s.title() for s in rates.index])
    ax.set_ylabel("Collision episodes (%)")
    ax.set_title("All 834 collisions occurred in the novelty-hazard family", loc="left",
                 color=NAVY, fontweight="bold")
    ax.legend(ncol=4, frameon=False, loc="upper left")
    ax.grid(axis="y", color="#E6EEF3", lw=.8)
    ax.text(.02, .50, "Descriptive rates; confirmatory inference uses\nthe frozen hierarchical model",
            transform=ax.transAxes, ha="left", va="top", color=GREY, fontsize=9)
    save(fig, "fig5_collision_by_family_publication")


def qualitative() -> None:
    frame = np.load(ROOT / "data/semantic_gazebo/validation/native/validation_0020.npz",
                    allow_pickle=True)
    rgb, labels = frame["rgb"], frame["labels"]
    # Publication inference at half resolution; the model itself was trained at 120x160.
    rgb_small = rgb[::2, ::2]
    models = [GaussianPixelModel.load(ROOT / f"models/semantic/g3_gazebo_ensemble/member_{i}.npz")
              for i in range(5)]
    probs, entropy, mi = ensemble_predict(models, rgb_small[None], temperature=1.6011450212498115)
    probs, entropy, mi = probs[0], entropy[0], mi[0]
    pred = probs.argmax(axis=-1)
    ontology = yaml.safe_load((ROOT / "configs/ontology.yaml").read_text())
    weights = np.asarray([c["hazard_weight"] for c in ontology["classes"]])
    risk = pixel_risk(probs, weights, mi, .25, uncertainty_scale=.008083)
    gt = labels[::2, ::2]
    fig, axes = plt.subplots(1, 5, figsize=(14.2, 3.2))
    panels = [
        (rgb_small, "RGB observation", None, None),
        (gt, "Ground truth", ListedColormap(CLASS_COLORS), (0, 5)),
        (pred, "Ensemble prediction", ListedColormap(CLASS_COLORS), (0, 5)),
        (mi, "Disagreement (MI)", "magma", (0, np.quantile(mi, .995))),
        (risk, "Semantic risk", "inferno", (0, 1)),
    ]
    for ax, (im, title, cmap, lim) in zip(axes, panels):
        kwargs = {"cmap": cmap} if cmap else {}
        if lim: kwargs.update(vmin=lim[0], vmax=lim[1])
        ax.imshow(im, **kwargs); ax.set_title(title, loc="left", fontsize=10.5); ax.axis("off")
    fig.suptitle("From appearance to planner-facing risk", x=.055, ha="left",
                 color=NAVY, fontsize=14, fontweight="bold")
    fig.subplots_adjust(top=.77, wspace=.04)
    save(fig, "fig2_qualitative_pipeline")


def case_studies(episodes: pd.DataFrame) -> None:
    keys = ["map_id", "route_id", "shift_family", "severity", "seed"]
    table = episodes.pivot_table(index=keys, columns="system_id", values="terminal_state", aggfunc="first")
    selected = [
        (("test_00", "test_00_r2", "novelty", 1, 4), "S3 succeeds where all comparators collide"),
        (("test_01", "test_01_r5", "novelty", 1, 2), "Counterexample: S3 collides; S1 and S2 succeed"),
        (("test_00", "test_00_r0", "camera", 1, 0), "Routine case: all four systems succeed"),
    ]
    fig, axes = plt.subplots(3, 1, figsize=(9.2, 5.7), sharex=True)
    code = {"success": 1, "collision": 0, "planner_failure": -.5, "false_arrival": -.5, "timeout": -.5}
    for ax, (key, title) in zip(axes, selected):
        row = table.loc[key]
        vals = [code.get(str(row.get(s)), -.5) for s in ["S0", "S1", "S2", "S3"]]
        colors = [TEAL if v == 1 else RED if v == 0 else GREY for v in vals]
        ax.barh([0, 1, 2, 3], [1]*4, color=colors, height=.72)
        for y, sid in enumerate(["S0", "S1", "S2", "S3"]):
            state = str(row.get(sid)); ax.text(.03, y, f"{sid}  {state.replace('_',' ')}",
                                               va="center", color="white", fontweight="bold")
        ax.set_yticks([]); ax.set_xlim(0, 1); ax.set_xticks([])
        ax.set_title(
            f"{title}\n{key[0]} · {key[1]} · {key[2]} L{key[3]} · seed {key[4]}",
            loc="left", fontsize=10.5, color=NAVY, pad=4,
        )
    fig.suptitle("Qualitative matched cases show both benefit and failure", x=.04, ha="left",
                 color=NAVY, fontsize=14, fontweight="bold")
    fig.subplots_adjust(top=.84, hspace=.72)
    save(fig, "fig6_matched_case_studies")


def main() -> None:
    style()
    h1 = json.loads((DERIVED / "confirmatory_h1.json").read_text())
    nav = json.loads((DERIVED / "confirmatory_navigation.json").read_text())
    episodes = pd.read_parquet(DERIVED / "episodes.parquet")
    reliability(h1); hypothesis_summary(h1, nav); family_collisions(episodes)
    qualitative(); case_studies(episodes)
    shutil.copy2(OUT / "fig4_hypotheses_publication.png", ROOT / "portfolio/assets/fig4_hypotheses.png")
    print(f"wrote publication assets to {OUT}")


if __name__ == "__main__":
    main()
