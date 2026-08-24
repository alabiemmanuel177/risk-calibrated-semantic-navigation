# Protected test route eligibility procedure

Status: predeclared before any navigation episode on `test_00`-`test_02`.

The protocol requires S0 to complete each candidate route in the clean condition before
that route is frozen. This is a narrow eligibility check, not a treatment evaluation or
confirmatory result. It is the only permitted pre-G6 navigation use of the protected
test maps.

## Fixed procedure

1. Commit the candidate maps, routes, hashes, S0 configuration and episode controller.
   Run only from a clean tree and record that commit SHA.
2. Run exactly one S0 episode with `shift=clean`, `severity=0`, and `seed=0` for each of
   the 18 candidate test routes. Do not run S1-S4.
3. The eligibility decision may read only terminal state, ground-truth arrival tolerance
   and collision status. Do not compare SPL, latency, clearance or any treatment metric.
4. A route is eligible only if that single episode succeeds without collision. Do not
   rerun a failed protected episode.
5. Do not tune S0, perception, risk weights, thresholds, routes or maps from these
   outcomes. Investigate general simulator defects on development/validation assets.
6. Record every attempt, including failures. Set `s0_clean_verified: true` only for an
   eligible route. The freeze tool must continue to reject any map with an ineligible
   route; resolving that condition requires an explicit protocol amendment before G6.
7. After all three map specifications qualify, run the guarded freeze command and
   timestamp the resulting commit. No additional protected episode is permitted until
   the G6 manifest and analysis plan are frozen.

This procedure does not authorise confirmatory analysis, route replacement, severity
tuning or model selection. Any such use invalidates the held-out claim.

## Version 1.1 replacement amendment

The researcher subsequently approved the finite replacement rule in protocol section
8 before any replacement candidate was generated or executed. It permits one
deterministic `_repl1` candidate per original failure under the committed seeds and
configuration in `configs/routes/replacements_v1_1.yaml`. It does not permit a second
replacement, modification or rerun of an original failure. Replacement eligibility
logs remain separate from confirmatory results.
