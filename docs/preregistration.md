# Preregistration

Status: DRAFT. Not valid until timestamped and committed before the confirmatory
campaign runs. Gate G6 depends on this file.

## Hypotheses

| ID | Hypothesis | Primary test | Success criterion |
| --- | --- | --- | --- |
| H1 | Post-hoc calibration reduces predictive miscalibration under held-out conditions. | ECE and NLL, raw vs calibrated. | Lower ECE and NLL, 95% CI excludes a practically trivial effect. |
| H2 | Risk-aware semantic navigation reduces collisions under distribution shift. | Mixed-effects logistic model over S0-S3. | S3 odds of collision lower than S1, no data leakage. |
| H3 | Safety gains do not require unacceptable in-distribution efficiency loss. | SPL and completion time, no-shift condition. | S3 median SPL >= 0.90 x S0 unless collision reduction justifies. |
| H4 | Benefit of calibrated uncertainty increases with shift severity. | System-by-severity interaction. | Interaction direction supports increasing relative benefit. |
| H5 | Uncertainty-triggered recovery improves mission completion. | S3 vs S4, secondary analysis. | Higher completion, bounded false-stop and recovery rates. |

H1 and H2 are primary. Secondary confirmatory contrasts are FDR-controlled at q = 0.05
using Benjamini-Hochberg.

## To be frozen before unblinding

- [ ] Map split assignment (development / validation / test) and map hashes
- [ ] Route coordinates and shortest-path lengths per route
- [x] Shift severity parameter values for all six families, levels 1-3 (validated and frozen 2026-08-24; `results/derived/shift_validation.json`)
- [ ] Number of seeds and routes in the confirmatory campaign
- [ ] Perception checkpoint hash and calibration temperature
- [ ] Risk weights w(k), lambda_u, lambda_a and planner lambdas
- [ ] Recovery threshold and persistence window for S4
- [ ] Collision contact filter and goal tolerance
- [ ] Invalid-episode rules (copied verbatim from protocol section 10)
- [ ] Analysis script versions and model formulas

## Power

Estimated from the pilot on development and validation maps only. Held-out test maps
are not inspected at any point during power estimation.

- Minimum practically important collision reduction: TBD (state before computing n)
- Clustering: random intercepts for map and route
- Method: simulation-based power

Protocol-v1.3 pilot rows are excluded from collision power because the full-body contact
endpoint was not measured. Only the corrected v1.6 development/validation pilot may
provide power inputs. If its collision incidence cannot identify the requested effect,
the result is `not estimable`; no zero-event substitution or protected-data inspection
is permitted.

## Timestamp

Frozen at: NOT YET FROZEN
Commit: NOT YET FROZEN
