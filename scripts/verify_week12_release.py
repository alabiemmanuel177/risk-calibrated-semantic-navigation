#!/usr/bin/env python3
"""Fail-fast validation for the local Week 12 dissemination package."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TITLE = (
    "Better Calibration Without Demonstrated Safety Gains: "
    "Risk-Calibrated Semantic Navigation Under Distribution Shift"
)
DATASET_DOI = "10.5281/zenodo.22181941"
# Preserve punctuation in frozen protocol evidence and append-only lab notes.
EM_DASH_EXEMPT = {
    "docs/protocol.md",
    "docs/preregistration.md",
    "docs/release_amendment_v2_1.md",
    "docs/release_amendment_v2_2.md",
    "docs/review/posterior-clock-validation-plan.md",
    # Supplied external correspondence is preserved verbatim, including punctuation.
    "docs/review/received/anonymous-review-2026-09-09.md",
    "docs/review/received/anonymous-review-round2-2026-09-09.md",
}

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
    "docs/landmark-perception-bridge.md",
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
    manuscript_pdf = ROOT / "paper/risk-calibrated-semantic-navigation.pdf"
    if manuscript_pdf.exists():
        extract = subprocess.run(
            ["pdftotext", str(manuscript_pdf), "-"], text=True, capture_output=True
        )
        if extract.returncode:
            problems.append("manuscript PDF text extraction failed")
        elif chr(0x2014) in extract.stdout:
            problems.append("manuscript PDF contains an em dash")
    text = (ROOT / "paper/manuscript.md").read_text()
    for term in ["FDR-controlled secondary claim", "all 834 collisions", "power for a proxy",
                 "ratio of median SPL", "0.0498", "4.6 Post-hoc"]:
        if term.lower() not in text.lower():
            problems.append(f"revised manuscript omits correction: {term}")
    corrected_path = ROOT / "results/derived/supplementary_2026_09_08/corrected_navigation_reporting.json"
    if corrected_path.exists():
        corrected = json.loads(corrected_path.read_text(), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
        for entry in corrected["analysis_sets"].values():
            if entry["secondary_multiplicity"]["status"] != "withdrawn":
                problems.append("corrected report does not withdraw invalid secondary FDR claim")
            if entry["model"]["gee_sensitivity"]["status"] != "non_estimable":
                problems.append("corrected GEE status is not non-estimable")
    else:
        problems.append("missing corrected reporting JSON")
    for phrase in [
        "H2 were supported", "H4 were supported", "establishes safer",
        "deep neural ensemble", "From Better Calibration to Unchanged Safety",
    ]:
        if phrase.lower() in text.lower(): problems.append(f"prohibited/incorrect claim in manuscript: {phrase}")
    if EXPECTED_TITLE not in text: problems.append("manuscript does not use the approved non-equivalence title")
    scope_terms = ["simulation-only", "three protected Gazebo maps", "diagonal-Gaussian pixel classifier"]
    readme = (ROOT / "README.md").read_text()
    if readme.splitlines()[0] != f"# {EXPECTED_TITLE}":
        problems.append("README H1 does not exactly match the approved study title")
    citation = (ROOT / "CITATION.cff").read_text()
    if f'title: "{EXPECTED_TITLE}"' not in citation:
        problems.append("CITATION.cff does not exactly match the approved study title")
    if "version: 1.0.0-rc.1" in citation or "date-released: 2026-08-30" in citation:
        problems.append("CITATION.cff incorrectly presents post-RC main as v1.0.0-rc.1")
    portfolio = (ROOT / "portfolio/index.html").read_text()
    if f"<title>{EXPECTED_TITLE}</title>" not in portfolio:
        problems.append("portfolio document title does not exactly match the approved study title")
    for term in scope_terms:
        if term.lower() not in readme.lower(): problems.append(f"README omits scope qualification: {term}")
    for path in ["README.md", "paper/manuscript.md", "release/PUBLICATION_RECORD.md"]:
        if DATASET_DOI not in (ROOT / path).read_text(): problems.append(f"{path} omits the dataset DOI")
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).split(b"\0")
    for raw_path in tracked:
        if not raw_path:
            continue
        path = raw_path.decode()
        if path in EM_DASH_EXEMPT or path.startswith("docs/lab-notes/"):
            continue
        try:
            content = (ROOT / path).read_text()
        except (UnicodeDecodeError, IsADirectoryError):
            continue
        if chr(0x2014) in content:
            problems.append(f"current text contains an em dash: {path}")
    bridge = (ROOT / "docs/landmark-perception-bridge.md").read_text()
    for term in ["semantic-observation/v1", "entity_id", "region_id", "not a missing Research 1 deliverable"]:
        if term.lower() not in bridge.lower(): problems.append(f"landmark bridge omits boundary term: {term}")
    if problems:
        raise SystemExit("Week 12 verification failed:\n- " + "\n- ".join(problems))
    status = subprocess.run(["git", "diff", "--check"], cwd=ROOT, text=True, capture_output=True)
    if status.returncode: raise SystemExit(status.stdout + status.stderr)
    print("Week 12 local release verification passed")


if __name__ == "__main__": main()
