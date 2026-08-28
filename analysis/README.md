# Analysis pipeline

Numbered, ordered, and the only thing permitted to produce a number that appears in the
paper. No figure or table is ever edited by hand.

| Script | Purpose |
| --- | --- |
| `00_make_manifest.py` | Emit an immutable manifest. Refuses while shift parameters are null or routes unfrozen. |
| `01_validate_logs.py` | Gate G2. Manifest coverage, duplicates, schema, provenance, raw and post-reboot exclusion reconciliation. `--allow-incomplete` audits a resumable campaign without waiving unexpected-row checks. |
| `02_compute_metrics.py` | Manifest-scoped raw summaries to `episodes.parquet`, `excluded_episodes.csv` and `by_condition.csv`, with hierarchical bootstrap CIs. |
| `03_fit_models.py` | Legacy pre-G6 exploratory models; never used for confirmatory inference. |
| `04_make_tables.py` | Tables 1-3 in csv, markdown and LaTeX. |
| `05_make_figures.py` | Figures 3-7 from H1 and manifest-scoped derived outcomes. Figure 6 is limited to the admitted S1-S3 component staircase. |
| `13_failure_taxonomy.py` | Deterministic proximal failure code for every non-success episode. |
| `14_confirmatory_h1.py` | Frozen H1 same-frame calibration analysis for both route sets. |
| `15_confirmatory_navigation.py` | Frozen H2-H4 models and sensitivities for both route sets. |
| `16_make_confirmatory_table.py` | Deterministic key-result table from frozen H1-H4 outputs. |

Run the whole chain with `make analyse`.

After the immutable campaign is complete, `make inventory` emits content hashes for
the external raw-summary, process-log and retained-bag dataset. An independent clean
clone regenerates the release outputs and compares them with
`scripts/verify_release_reproduction.py`; paths and file timestamps are never used as
identity.

## Injected-fixture check (gate G5)

Before trusting the pipeline on real data, inject a known-bad episode into a copy of the
results directory and confirm `01_validate_logs.py` fails. An analysis that cannot detect
a corrupted run cannot certify a clean one. See `tests/test_validate_detects_corruption.py`.
