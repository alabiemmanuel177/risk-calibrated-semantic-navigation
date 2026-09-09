# Response to the supplied anonymous review

Review date: 9 September 2026. Recommendation: **Minor Revision**.
The [received text](received/anonymous-review-2026-09-09.md) is preserved separately.
It was supplied by the author through this conversation; reviewer identity, independence
and venue provenance have not been independently verified. This document records
implemented responses, not acceptance or a completed second review.

## Major comment 1: Nonparametric prospective sensitivity

Added manuscript section 4.10 and a separate reviewer supplement. The unchanged
collision estimate is +1.736 pp and frozen t interval is [+0.002, +3.470] pp.
The exact map sign-flip p-value is 0.0667; the exact conditional scenario-label
p-value is 0.0315; the whole-map percentile bootstrap interval is [+0.116, +3.472] pp.

The map bootstrap resamples all 18 paired scenarios together and computes its entire
finite empirical distribution by integer convolution. No Monte Carlo tuning or
bootstrap tail p-value is involved. Small exhaustive-enumeration tests verify the
calculations. Map exchangeability/symmetry, the scenario sharp null and no-interference
assumption, and bootstrap map-representativeness are explicit. The different tests
are not presented as interchangeable or assumption-free. Their significance verdicts
differ, supporting the requested emphasis on failed benefit and adverse observed
direction rather than a general harm claim. All sensitivities are post-review and
unadjusted; the frozen primary analysis and chronology remain unchanged.

## Major comment 2: Costmap and robotics mechanism

Expanded section 5 around the recorded NavFn-Dijkstra global planner and MPPI local
controller. It explains pre-projection uncertainty injection, soft-cost scaling/capping,
maximum fusion preserving reserved obstacle values, subsequent inflation, and MPPI's
cost/path/goal critics. The costmap's lambda_u=0 avoids double-counting an uncertainty
term already incorporated into the perception grid.

The discussion now connects reduced commanded speed, the -0.0090 m mean hazard-circle
clearance proxy difference and generic-control outcomes. It distinguishes that proxy
from LiDAR clearance and full-body clearance. The generic control is more prominent:
215 collisions and 267 total failures, compared with 179 and 235 without the penalty.
Its image-space budget is not claimed to match final costs. A change in relative
route/trajectory scores is explicitly a proposed explanation. Oscillation, twitching
and corner-hugging were not quantified and are not reported as findings.

## Major comment 3: Non-collision terminal failures

Added an aggregate failure sensitivity in section 4.10 and the reviewer supplement.
It counts all unsuccessful terminal states: 235/864 (27.20%) without uncertainty
cost, 247/864 (28.59%) with disagreement and 267/864 (30.90%) with generic cost.
The primary-arm composite difference is +1.389 pp; its map-bootstrap interval is
[-0.463, +3.356] pp, map sign-flip p=0.2043 and scenario label-swap p=0.1753.
Matched transitions are 39 worsenings versus 27 improvements. The ordering persists,
but the composite interval includes zero. This is secondary, does not replace the
collision endpoint, and does not imply equal severity of the component failures.

## Reproducibility and minor comments

| Comment | Response and location |
|---|---|
| Explicit SciPy dependency | Added requirements-review.txt: NumPy 2.4.4 and SciPy 1.18.0, tested with Python 3.12.3. The packet includes isolated-environment installation commands. The t critical value remains computed by SciPy. |
| Interval formatting | Standardized main-text intervals as bracketed endpoints, with explicit signs for effect intervals; distinguished credible intervals from confidence/working intervals. Earlier frozen supplements retain their historical source formatting and stage notices. |
| Quasi-complete separation | Section 4.8 names the zero-event-family separation, explains weak likelihood information and prior sensitivity, and relates it cautiously to the non-finite GEE fit. |
| Computational versus statistical validity | Section 4.8 limits the resolved problem to sampling convergence; it explicitly retains separation, prior dependence and calibration limits. |
| Small coverage diagnostic | Seven-of-ten coverage remains a small diagnostic with a wide Wilson interval, not a precise estimate of nominal coverage. |
| Unmeasured controller dynamics | Section 5 identifies unmeasured dynamics as unverified explanations rather than findings. |
| 29 worsenings versus 14 improvements | Retained beside the principal results in 4.9 and repeated alongside the sensitivity in 4.10. |
| Generic-cost prominence | Section 5 now explains why adding positive traversable-space cost is not equivalent to useful risk information or greater caution. |
| Generalizability | Section 5 explicitly excludes claims about modern segmentation, spatially regularized uncertainty, conformal sets and other untested representations. |
| Chronology | All pre-outcome geometry amendments, admission checks, frozen sources and protected data remain unchanged. The new analysis plan explicitly records its post-review status. |

The scientific conclusion remains: improved upstream calibration did not establish
the specified closed-loop safety benefit in this architecture. Reviewer reassessment
and any publication decision remain outstanding.

## Revision verification

All 283 tests pass. The 28-page revised PDF was visually inspected, and its text
remains within page bounds. A fresh Python environment installed the pinned review
dependencies; the extracted ZIP passed its verifier and regenerated both new
analysis artifacts byte-for-byte. All 125,529 archived evidence files and the
released episode CSV remain unchanged. The machine-readable check record is
`results/derived/reviewer_revision_2026_09_09/verification.json`.
