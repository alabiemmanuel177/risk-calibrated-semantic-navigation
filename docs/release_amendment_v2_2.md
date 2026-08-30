# Protocol v2.2 — confirmatory durability-deviation amendment

Status: **FROZEN AFTER EXECUTION, BEFORE AGGREGATE CONFIRMATORY ANALYSIS.**

Frozen at: **2026-08-30T17:15:29+01:00**

Manifest SHA-256:
`6de6fb3a4538a57ab05e6dc1eeb63f2bd2e6e21e3660f1a4aa1fed205dec5dc5`

## Audit finding

The completed archive contains exactly 6,840 unique, schema-valid manifest rows and 20
immutable infrastructure-invalid rows reconciled to the append-only exclusion ledger.
The scheduling journal nevertheless proves that three S3 `test_00_r4`, lighting,
severity-3 keys (seeds 0, 1 and 2) finished in session
`684a8f24-de42-47be-8757-b92d3fd61ab4` before an unclean host shutdown. Their result
files were not durable after restart. The automatic incomplete-key scanner therefore
executed those keys again in session `2042384b-dd0d-45a6-9705-0eddff56f473`. The
surviving rows are from the second execution.

This is a release-integrity deviation. Immutable result-table coverage is exact once,
but execution-attempt exact once is false for those three keys. Raw CSVs, journal
records, process logs, bags, sparse/empty artifacts and exclusions remain unchanged.

## Fixed handling

1. The three keys and both journal finishes are declared in
   `manifests/confirmatory_execution_deviations_v2_2.json`. No additional key may be
   added after aggregate analysis begins.
2. The primary balanced and originally-eligible analyses retain the surviving rows,
   because the host loss and rescheduling decision were not based on navigation or
   perception outcomes.
3. A mandatory execution-integrity sensitivity drops the affected
   map-route-shift-severity-seed strata across all four systems (12 rows), preserving
   system balance. The affected S3 rows are not examined in isolation to choose this
   rule.
4. G7 reports both facts explicitly: 6,840/6,840 exact surviving rows and three declared
   reexecuted keys. It must not state that the campaign ran every key exactly once.
5. Two NUL-prefixed journal records are parsed only by removing their recorded NUL
   prefixes; the raw journal is never rewritten. Seven zero-byte CSV artifacts and two
   recovery archive entries are inventoried, not treated as result rows.
6. The frozen manifest, systems, models, maps, controller, thresholds, hypotheses,
   estimands, seeds, exclusions and stopping rules remain unchanged.

The handling rule was selected from scheduling and durability evidence before any
aggregate confirmatory estimate, interval, model coefficient or hypothesis decision
was computed. During teardown debugging, two unrelated terminal labels and the affected
rows' successful terminal label were subsequently viewed before this file was
committed; this is disclosed rather than described as fully outcome-blind.
