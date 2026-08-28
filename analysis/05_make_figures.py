#!/usr/bin/env python3
"""Regenerate every paper figure from derived data.

Minimum figure set from the protocol:
  1 architecture diagram (drawn by hand, not generated here)
  2 qualitative RGB / prediction / uncertainty / risk costmap panel (from bags)
  3 reliability diagram before and after calibration
  4 collision and success by shift family and severity
  5 safety-efficiency Pareto
  6 ablation plot
  7 failure taxonomy distribution
"""
from __future__ import annotations

import argparse
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

SYSTEM_ORDER = ["S0", "S1", "S2", "S3", "S4"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--derived", default="results/derived")
    args = ap.parse_args()
    d = pathlib.Path(args.derived)
    src = d / "by_condition.csv"
    if not src.exists():
        print(f"{src} not found. Run 02_compute_metrics.py first.", file=sys.stderr)
        return 1
    agg = pd.read_csv(src)
    figs = d / "figures"
    figs.mkdir(exist_ok=True)

    # Figure 4: severity trend per shift family, one panel each.
    families = [f for f in agg.shift_family.unique() if f != "clean"]
    if families:
        for metric, label in (("collision_mean", "Collision rate"),
                              ("success_mean", "Task success rate")):
            n = len(families)
            fig, axes = plt.subplots(1, n, figsize=(3.0 * n, 3.2), sharey=True)
            axes = [axes] if n == 1 else list(axes)
            for ax, fam in zip(axes, families):
                sub = agg[agg.shift_family == fam]
                for sysid in SYSTEM_ORDER:
                    s = sub[sub.system_id == sysid].sort_values("severity")
                    if s.empty:
                        continue
                    ax.plot(s.severity, s[metric], marker="o", label=sysid)
                    lo, hi = f"{metric[:-5]}_lo", f"{metric[:-5]}_hi"
                    if lo in s and hi in s:
                        ax.fill_between(s.severity, s[lo], s[hi], alpha=0.15)
                ax.set_title(fam)
                ax.set_xlabel("severity")
                ax.set_xticks([0, 1, 2, 3])
            axes[0].set_ylabel(label)
            axes[-1].legend(fontsize=8)
            fig.suptitle(f"{label} by shift family and severity")
            fig.tight_layout()
            fig.savefig(figs / f"fig4_{metric}.png", dpi=200)
            fig.savefig(figs / f"fig4_{metric}.pdf")
            plt.close(fig)

    # Figure 5: safety-efficiency Pareto. The planner that never moves is safe and useless.
    fig, ax = plt.subplots(figsize=(4.5, 4.0))
    for sysid in SYSTEM_ORDER:
        s = agg[agg.system_id == sysid]
        if s.empty:
            continue
        ax.scatter(s.spl_mean, 1.0 - s.collision_mean, label=sysid,
                   s=28 + 18 * s.severity, alpha=0.75)
    ax.set_xlabel("SPL (efficiency)")
    ax.set_ylabel("1 - collision rate (safety)")
    ax.set_title("Safety-efficiency trade-off\nmarker size = shift severity")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(figs / "fig5_pareto.png", dpi=200)
    fig.savefig(figs / "fig5_pareto.pdf")
    plt.close(fig)

    # Figure 7: complete deterministic failure taxonomy.
    tax = d / "taxonomy.csv"
    if tax.exists():
        t = pd.read_csv(tax)
        fig, ax = plt.subplots(figsize=(6.5, 3.6))
        if t.empty:
            ax.text(.5, .5, "No non-success episodes", ha="center", va="center")
            ax.set_xticks([])
        else:
            counts = t.groupby(["system_id", "failure_code"]).size().unstack(fill_value=0)
            counts.plot(kind="bar", stacked=True, ax=ax)
        ax.set_ylabel("episodes")
        ax.set_title("Failure taxonomy by system")
        fig.tight_layout()
        fig.savefig(figs / "fig7_taxonomy.png", dpi=200)
        fig.savefig(figs / "fig7_taxonomy.pdf")
        plt.close(fig)
    else:
        print("REFUSING: taxonomy.csv absent; run 13_failure_taxonomy.py", file=sys.stderr)
        return 1

    print(f"wrote figures to {figs}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
