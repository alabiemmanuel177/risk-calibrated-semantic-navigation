# Release package

This directory separates a small reproducible software release from the external research
dataset. The confirmatory evidence is immutable; publishing must not rename, edit, or
silently omit failed or invalid runs.

## Release units

1. **Source release** — repository files at the tagged commit, excluding generated build
   trees and all external results.
2. **Core evidence dataset** — 6,840 immutable episode summaries, exclusion ledger,
   scheduling journal, process logs, frozen manifest, derived tables/figures, and the
   machine-readable inventory. This is sufficient to regenerate reported inference.
3. **Retained-bag corpus** — approximately 1.01 TB of MCAP files. Publish as a separately
   versioned, checksum-addressed optional artifact because most reproducers do not need it.
4. **G3 perception sample** — paired Gazebo RGB/depth/semantic scenes and model checkpoint,
   labeled as component evidence rather than a naturalistic benchmark.

## Local verification

```bash
python3 scripts/check_analysis_environment.py
make test
make analyse
python3 scripts/build_release_inventory.py \
  --manifest manifests/confirmatory.csv \
  --results results/raw/confirmatory \
  --journal results/raw/confirmatory/scheduling_confirmatory.jsonl \
  --exclusions results/exclusions.log \
  --logs results/logs --bags results/bags/confirmatory \
  --execution-deviations manifests/confirmatory_execution_deviations_v2_2.json \
  --out results/derived/confirmatory/release_data_inventory.json
python3 scripts/verify_week12_release.py
python3 scripts/package_week12_release.py
```

The packager writes a source archive, a core-evidence archive, and `SHA256SUMS` under the
ignored `release/artifacts/` directory. It intentionally does not duplicate the 1.01 TB bag
corpus; that corpus remains governed by the frozen inventory.

## Publishing boundary

The source repository is published at
<https://github.com/alabiemmanuel177/risk-calibrated-semantic-navigation>; local `main` and
`origin/main` were verified at the initial Week 12 content commit `da7a60f`. The compact
confirmatory core dataset is published at <https://doi.org/10.5281/zenodo.22181941>; the
published archive SHA-256 is
`59c7205afb5b4919b711a7d30e8a08dadb5983271bf7e61a966490199efea6e0`.

`v1.0.0-rc.1` is an immutable historical release-candidate snapshot. Post-RC `main`
contains the DOI, recovery-portability correction, approved title, and subsequent
integration work; stable links pinned to the RC do not contain those changes. Do not move
or overwrite the tag. The reviewed final source release must use a new tag.

The remaining publication actions are to:

- complete external review and the final venue-format/citation audit;
- create the final source tag/release after that review;
- submit the preprint and record its permanent URL;
- optionally archive the separately inventoried 1.01 TB bag corpus, or declare it unavailable.

The core dataset is sufficient to regenerate the reported inference. The optional bag corpus
is not required for the documented table and figure reproduction path.
