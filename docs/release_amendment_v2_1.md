# Protocol v2.1 — outcome-blind release-integrity amendment

Status: **FROZEN DURING CONFIRMATORY EXECUTION, BEFORE PROTECTED ANALYSIS.**

Frozen at: **2026-08-28T01:58:11+01:00**

Outcome-blind implementation commit:
`c7ddf095952ba036c593cdb2c28b78e273db87d5`

Parent execution commit:
`64f033396491d44d642ce2ba10cca76ddb43004a`

The protected campaign was still running when this amendment was committed in an
isolated clone. No protected success, collision, SPL, calibration, model coefficient,
effect estimate, interval, or hypothesis result was read. The live execution worktree
was not modified. The amendment commit is applied verbatim only after execution ends.

## Scope

This amendment repairs release implementation defects without changing the frozen
manifest, systems, models, controller, maps, routes, shifts, seeds, exclusions,
estimands, practical thresholds, bootstrap hierarchy, bootstrap seed, posterior draw
count, model formulas, or G6 success criteria.

1. Historical measurement-v2 pilot rows may omit only the eight fields introduced by
   measurement v3. All other v2 fields remain mandatory; all v3 rows still require the
   complete current schema.
2. The campaign audit recognizes the 76 prospectively fixed successful-bag candidates
   and still rejects any unplanned retained success bag or missing required bag.
3. The audit reconciles only the single separately declared clean-source guard refusal
   that produced no immutable row. Any other no-row finish remains a failure.
4. `make analyse` validates and audits the manifest-scoped confirmatory archive, runs
   frozen scripts 14 and 15 for both route sets, and packages the H1-H4 key table. It no
   longer invokes the obsolete pre-G6 script 03 for confirmatory inference.
5. The analysis dependency set is exact-version locked and checked before analysis.
6. The preregistered Benjamini-Hochberg rule across H3 and H4 is now executed. The H3
   directional input is the finite-sample corrected bootstrap tail probability
   `Pr(S3/S0 median SPL ratio <= 0.90)`. The H4 directional input is the finite-sample
   corrected posterior tail probability `Pr(severity slope >= 0)`. BH is applied at
   `q=0.05` within each prespecified route set. The existing interval and practical
   criterion must also pass; multiplicity adjustment cannot turn a failed effect
   criterion into success.
7. Statsmodels' variational-fit initialization is explicitly seeded with the already
   frozen analysis seed, `20260827`, while restoring the caller's RNG state afterward.
   This removes run-to-run optimizer drift without changing the model or priors.
8. H1 applies the same append-only exclusion ledger as the manifest-scoped metrics
   input used by H2-H4. Thus a declared non-invalid external interruption cannot enter
   H1 merely because H1 reconstructs calibration statistics directly from raw rows.
9. The external release dataset receives a deterministic, path-independent SHA-256
   inventory of immutable summaries, confirmatory run logs, retained bags, the journal,
   manifest and exclusion ledger. A separate verifier requires byte-identical frozen
   H1-H4 JSON and key-result tables from the independent clean-clone rerun.
10. Every included non-success episode receives exactly one proximal failure code using
    a frozen hierarchy of terminal state and logged planning/recovery events. No
    protected-data-derived threshold or subjective post-hoc recoding is permitted, and
    Figure 7 now fails closed if the taxonomy was not generated.
11. Figure 3 is generated from H1's frozen 15-bin same-frame sufficient statistics.
    Figure 6 is limited to the admitted S1 raw-confidence, S2 calibrated and S3
    disagreement component staircase; it does not imply that an unadmitted temporal-
    smoothing or alternative-ensemble treatment was executed.

The balanced replacement set remains primary. The originally eligible set remains the
mandatory sensitivity analysis. Both are always emitted in the same key-result table.
