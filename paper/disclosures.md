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
- Mean validation mutual information was 0.00192, but normalized mean disagreement was
  0.1992, corresponding to mean additive risk 0.0498 and p95 risk 0.25 before final clipping.
  Raw disagreement magnitude does not establish negligible deployed influence.
- The generated navigation worlds contain walls and conventional obstacles. The novelty
  treatment supplies the protocol's semantic hazard, but the base worlds do not offer a
  broad ecology of transparent or below-scan-plane hazards.
- All 834 collisions occurred in novelty; the other five shifted families had zero.
  Novelty collision rates were approximately 76-81%. The six-family pooled endpoint
  mixes observed zero-event conditions with one very difficult family. Only three
  independent protected maps were evaluated in the original confirmatory campaign.
- The reported 84.18% pilot power used a proxy t test, not the final H2 estimator and
  complete decision rule. The post-hoc actual-rule simulation is reported separately.
- The original H3/H4 BH inputs were not validated p-values. The FDR claim is withdrawn;
  H3 retains its unadjusted ratio-of-medians interval result.
- S2 versus S3 changes ensemble size, temperature, and uncertainty cost together. It
  cannot identify the independent causal contribution of disagreement.
- The main model uses mean-field variational inference. Supplementary prior and
  estimation checks do not constitute proof of posterior interval coverage.
  The subsequent independent Pólya–Gamma sampler converged for all three original
  prior settings and ten simulated datasets. Prior sensitivity remains; simulated
  interval coverage was only 7/10, with substantial bias despite 10/10 criterion passes.
- S4 was withdrawn before the confirmatory freeze because no distinct recovery controller
  met admission requirements. The campaign compares S0-S3 only.
- The GEE sensitivity fit returned non-finite estimates, consistent with numerical
  instability/separation, and is non-interpretable. The frozen hierarchical Bayesian model
  remains the primary model.
- The campaign ran on one workstation. Although routes, shifts, and seeds are replicated,
  hardware and simulator implementation are not.

A separately frozen 48-map, 2,592-episode follow-up is complete. Its three arms hold
the calibrated five-member ensemble fixed and vary only the disagreement penalty or
its spatially uniform generic-cost control. All three visual conditions contain low
unmapped physical hazards. This targeted extension is not broad naturalistic validation
or physical-robot transfer. All attempts have valid recordings without replacements
or exclusions, but navigation failures remain: the zero-penalty/disagreement/generic
arms had 179/194/215 collisions and 629/617/597 successes out of 864 episodes each.
The remaining 56/53/52 outcomes were planner failure, false arrival or timeout.
The primary difference was +1.736 percentage points (95% working interval +0.002 to
+3.470), failing the frozen benefit criterion. Its near-zero lower bound should not
be converted into a robust general harm claim. Stage measurements and paired behavior
show the deployed penalty was active; they do not establish safety benefit.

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
test reproduced H1-H4 JSON and key tables byte-for-byte with 249 tests passing. A prior release suite passed 258 tests after recovery-guard and separately
scoped Research 3 bridge checks. The earlier local reporting revision passed 266 tests, including
supplementary estimator reproduction and mechanism-audit checks. The 1 TB retained-bag corpus is packaged separately from
the compact summary release;
release users must verify every external file against the inventory before analysis.

The follow-up adds isolated analysis dependencies, immutable runtime snapshots, raw
recordings, per-attempt clock checks, complete outcome reconciliation, independent
sampler diagnostics and evidence checksums. The current suite has 283 passing tests.
The original frozen estimates and published DOI are unchanged; the new follow-up and
reporting artifacts remain local and unpublished pending human review.

The subsequent reviewer response adds explicitly post-hoc paired-label/sign-flip and
map-bootstrap sensitivities, including an all-failure endpoint. Their assumptions,
unadjusted status and differing significance conclusions are reported separately.
Quasi-complete separation and prior dependence remain despite sampling convergence;
seven-of-ten coverage is only a small diagnostic. A supplied anonymous review recommends
Minor Revision, but reviewer identity/provenance are not independently verified and
acceptance of these revisions has not been received. The earlier local-stage source
and publication inventories remain historical, not the manifest of this response.

The confirmatory core dataset is archived at
<https://doi.org/10.5281/zenodo.22181941>. Its archive SHA-256 is
`59c7205afb5b4919b711a7d30e8a08dadb5983271bf7e61a966490199efea6e0`.

## Conflicts and funding

No conflict of interest or external funding source has been declared in the repository.
The author must update this statement if the submission venue requires a more specific
disclosure.
