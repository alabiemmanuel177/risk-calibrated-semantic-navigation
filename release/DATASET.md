# Dataset release specification

## Identity

- Study: Better Calibration Without Demonstrated Safety Gains: Risk-Calibrated Semantic Navigation Under Distribution Shift
- Confirmatory manifest SHA-256: `6de6fb3a4538a57ab05e6dc1eeb63f2bd2e6e21e3660f1a4aa1fed205dec5dc5`
- Planned rows: 6,840
- Analyzed rows: 6,820
- Measurement contract: 3.0
- License proposal: CC BY 4.0 for data; MIT for code
- Published core dataset DOI: <https://doi.org/10.5281/zenodo.22181941>
- Core archive SHA-256: `59c7205afb5b4919b711a7d30e8a08dadb5983271bf7e61a966490199efea6e0`

## Recommended archival layout

```text
rcn-confirmatory-core-v1/
  manifests/
  results/raw/confirmatory/
  results/logs/
  results/derived/confirmatory/
  results/exclusions.log
  README.md
  SHA256SUMS

rcn-retained-bags-v1/
  results/bags/confirmatory/
  release_data_inventory.json
  README.md
```

The core archive should be independently downloadable. The 1.01 TB bag corpus may require
multipart objects or an institutional data service; do not make the core analysis depend on
downloading it.

## Validation

Verify the external tree against
`results/derived/confirmatory/release_data_inventory.json`, then run `make analyse` from an
exact dependency environment. The release verifier requires byte-identical H1-H4 JSON and
key tables. Pilot v1.25 rows use measurement v2 and must be validated against that historical
contract if released separately.

## Responsible use

The dataset contains simulated robot telemetry only. It does not certify safe physical
deployment. Users should preserve run identifiers, exclusions, amendments, and the
execution-integrity sensitivity when deriving study-level claims.
