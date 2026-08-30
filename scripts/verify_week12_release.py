#!/usr/bin/env python3
"""Fail-fast validation for the local Week 12 dissemination package."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]

REQUIRED = [
    "paper/manuscript.md", "paper/literature-review.md", "paper/disclosures.md",
    "paper/case-studies.md", "paper/risk-calibrated-semantic-navigation.pdf",
    "paper/figures/fig1_architecture.png", "paper/figures/fig2_qualitative_pipeline.png",
    "paper/figures/fig3_reliability_publication.png",
    "paper/figures/fig4_hypotheses_publication.png",
    "paper/figures/fig5_collision_by_family_publication.png",
    "paper/figures/fig6_matched_case_studies.png",
    "paper/video/risk_calibrated_nav_demo_90s.mp4", "paper/video/voiceover.md",
    "portfolio/index.html", "portfolio/styles.css", "release/DATASET.md",
    "release/RELEASE_CHECKLIST.md", "docs/review/reviewer-packet.md",
]


def main() -> None:
    problems = [f"missing {p}" for p in REQUIRED if not (ROOT / p).is_file()]
    nav = json.loads((ROOT / "results/derived/confirmatory/confirmatory_navigation.json").read_text())
    h1 = json.loads((ROOT / "results/derived/confirmatory/confirmatory_h1.json").read_text())
    if not h1["primary_success"]: problems.append("H1 source no longer reports success")
    b = nav["analysis_sets"]["balanced_replacement"]
    expected = (False, True, False)
    got = (b["model"]["h2"]["success"], b["h3"]["success"], b["model"]["h4"]["success"])
    if got != expected: problems.append(f"unexpected H2/H3/H4 decisions: {got}")
    video = ROOT / "paper/video/risk_calibrated_nav_demo_90s.mp4"
    if video.exists():
        probe = subprocess.run(["gst-discoverer-1.0", str(video)], text=True, capture_output=True)
        if probe.returncode or "0:01:30." not in probe.stdout: problems.append("demo video is not 90 seconds")
    text = (ROOT / "paper/manuscript.md").read_text()
    for phrase in ["H2 were supported", "H4 were supported", "establishes safer", "deep neural ensemble"]:
        if phrase.lower() in text.lower(): problems.append(f"prohibited/incorrect claim in manuscript: {phrase}")
    if problems:
        raise SystemExit("Week 12 verification failed:\n- " + "\n- ".join(problems))
    status = subprocess.run(["git", "diff", "--check"], cwd=ROOT, text=True, capture_output=True)
    if status.returncode: raise SystemExit(status.stdout + status.stderr)
    print("Week 12 local release verification passed")


if __name__ == "__main__": main()
