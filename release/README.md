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

No remote is configured and the current GitHub credential is invalid. The local package
can be completed and verified, but “published” must remain unchecked until a human:

- authenticates `gh` and adds the intended repository remote;
- chooses an archival dataset host (Zenodo, OSF, institutional repository, or equivalent);
- uploads the core dataset and optional bag corpus;
- records persistent identifiers and exact checksums in `release/PUBLICATION_RECORD.md`.

Do not place a fabricated DOI or placeholder repository URL in the paper.
