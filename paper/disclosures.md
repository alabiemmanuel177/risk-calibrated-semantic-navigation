# Research disclosures

## Limitations

- The study is simulation-only. Gazebo contacts, rendering, dynamics, and sensor noise do
  not establish physical-robot safety.
- The perception model is a dependency-light five-member diagonal-Gaussian pixel
  classifier, not a production neural segmentation model. It is suitable for testing the
  integration and hypothesis pipeline, but its capacity and uncertainty behavior limit
  generalization.
- The paired Gazebo perception corpus uses staged primitive props. It is not a naturalistic
  robotics vision dataset.
- Absolute confirmatory calibration remained poor despite relative improvement: pooled
  15-bin ECE was approximately 0.269 before and 0.206 after temperature scaling.
- Mean mutual information was only 0.00192, limiting the practical contribution of the
  uncertainty term after scaling.
- The generated navigation worlds contain walls and conventional obstacles. The novelty
  treatment supplies the protocol's semantic hazard, but the base worlds do not offer a
  broad ecology of transparent or below-scan-plane hazards.
- Clean navigation had a ceiling effect and the novelty family had a floor effect. These
  conditions reduce power to distinguish systems even with paired execution.
- S4 was withdrawn before the confirmatory freeze because no distinct recovery controller
  met admission requirements. The campaign compares S0-S3 only.
- The GEE sensitivity fit returned non-finite estimates, consistent with numerical
  instability/separation, and is non-interpretable. The frozen hierarchical Bayesian model
  remains the primary model.
- The campaign ran on one workstation. Although routes, shifts, and seeds are replicated,
  hardware and simulator implementation are not.

## Integrity deviations

Twenty prespecified infrastructure-invalid rows were excluded according to the frozen
rules, leaving 6,820 analyzed episodes. After the campaign, the journal audit found three
automatic reexecutions whose earlier pre-reboot writes were not durable. No surviving
manifest key is duplicated, but execution-attempt exact once is false. Protocol v2.2
preserves the evidence and requires a sensitivity analysis dropping the affected matched
strata across every system; all four hypothesis decisions remain unchanged.

The audit also records 442 post-snapshot nonzero process exits, primarily the known Gazebo
bridge allocator defect. No valid row has a pre-snapshot process death. These rows were
retained and disclosed rather than retrospectively reclassified.

## Ethics and safety

No human participants, personal data, animals, or field deployment were involved. The
semantic class “person or dynamic obstacle” is simulated. The work must not be read as a
safety certification: a physical deployment requires hardware contact validation,
fail-safe braking, real-world perception evaluation, operational hazard analysis, and
independent safety review. Simulator ground truth was used only for evaluation and never
provided to the planner.

## AI assistance

Generative AI assisted with code review, experiment orchestration, documentation drafting,
figure and release-asset generation, and consistency checks. The human researcher approved
protocol amendments, controlled the workstation, and remains responsible for the study,
claims, data release, authorship, and final submission. AI-generated text and code were
checked against committed source files and machine-readable results. No AI system is listed
as an author.

## Reproducibility

The protocol, amendments, immutable manifest, exact dependency lock, model/configuration
hashes, analysis code, exclusion ledger, scheduling journal, and release inventory are
versioned. `make analyse` is hard-scoped to `manifests/confirmatory.csv`. A clean-clone G7
test reproduced H1-H4 JSON and key tables byte-for-byte with 249 tests passing. The current
release suite passes 251 tests after adding recovery-guard regressions for minimal-PATH
portability and fail-closed kernel-log scanning. The 1 TB retained-bag corpus is packaged
separately from the compact summary release;
release users must verify every external file against the inventory before analysis.

The confirmatory core dataset is archived at
<https://doi.org/10.5281/zenodo.22181941>. Its archive SHA-256 is
`59c7205afb5b4919b711a7d30e8a08dadb5983271bf7e61a966490199efea6e0`.

## Conflicts and funding

No conflict of interest or external funding source has been declared in the repository.
The author must update this statement if the submission venue requires a more specific
disclosure.
