# Human review packet

Revised 9 September 2026 after the supplied anonymous **Minor Revision** review.
See [the point-by-point response](response-to-reviewer.md),
[received review](received/anonymous-review-2026-09-09.md) and
[provenance record](../../results/derived/reviewer_revision_2026_09_09/review_receipt.json).
The revisions await reassessment; reviewer acceptance is not claimed. Automated
checks and AI-assisted revisions are not human review. The author can use the
invitation draft for another reviewer or return this response with the
[downloadable packet](../../release/human-review-2026-09-09.zip).

## What is being reviewed

This is a simulation-only ROS 2/Gazebo navigation study, followed by explicitly
separate reporting corrections, posterior diagnostics and a prospectively frozen
matched-ensemble experiment. Please challenge the claims; agreement with the
author's interpretation is not an acceptance requirement.

| Evidence stage | Result and distinction |
|---|---|
| Original confirmatory study | 6,840 planned episodes, 6,820 analyzed, three maps. H1 calibration supported; H3 meets its unadjusted median-SPL interval criterion. H2 collision reduction and H4 severity interaction unsupported. All 834 collisions were in novelty. |
| Reporting correction | Original BH inputs were not validated p-values; the secondary FDR claim is withdrawn. The reported 84.18% power concerned a proxy test, not the actual five-point H2 rule. Original outputs remain archived. |
| Posterior investigation | All 13 independent Polya-Gamma fits pass sampling diagnostics. Prior sensitivity remains. Simulated coverage is 7/10 despite 10/10 rule passes; these are not reliable power estimates. Failed sampler attempts are retained. |
| Prospective follow-up | 48 new maps, 2,592 episodes, 864 matched scenarios; identical calibrated five-member ensemble with zero penalty, disagreement penalty, or uniform generic cost. Collisions: 179/864, 194/864, 215/864. Primary disagreement-minus-zero difference: +1.736 pp, 95% working interval [+0.002, +3.470]; benefit criterion not met. |

All follow-up attempts have valid recordings, but not all navigation succeeded.
Planner failure, false arrival and timeout remain in the denominator. The near-zero
lower interval bound does not justify a broad harm claim. The penalty changed costs,
speeds and trajectories without demonstrating a safety benefit. Physical transfer
and broad naturalistic hazard coverage remain untested.

## Suggested reading order

1. Read the [revised manuscript](../../paper/risk-calibrated-semantic-navigation.pdf),
   especially the abstract, sections 3.4, 4.6-4.10 and discussion. The first two appended
   supplements are preserved historical stages; subsequent supplements report the
   completed prospective study and the new reviewer-requested sensitivities.
2. Read [disclosures](../../paper/disclosures.md) and the
   [six-concern completion map](limitations-resolution-completion.md).
3. Inspect the original [preregistration](../preregistration.md),
   [protocol](../protocol.md), [reporting amendment](../release_amendment_v3_0.md),
   and separately [frozen follow-up plan](remaining-limitations-plan.md).
4. Check [the compact evidence guide](../../release/human-review/README.md).
   The episode CSV permits independent reconstruction of the new primary comparison.
   It does not replace inspection of raw recordings or posterior draws.
5. Return [the blank review form](human-review-form.md). A focused first pass may take
   60-90 minutes; statistical or raw-data reproduction may require substantially longer.

## Questions requiring human judgment

For reassessment, focus on section 4.10: map sign-flip p=0.0667, conditional scenario
label-swap p=0.0315, and map-bootstrap collision interval [+0.116, +3.472] pp.
The aggregate-failure interval crosses zero. The supplied response explains why
these checks have different assumptions and do not strengthen a general harm claim.

1. **Claims:** Are H1, unadjusted H3, unsupported original H2/H4 and the adverse-direction
   follow-up kept distinct? Is the near-zero interval boundary treated appropriately?
2. **Inference:** Is withdrawal of BH/FDR and proxy-power claims sufficient? Is the
   equal-map paired Student-t analysis defensible with 48 maps and sparse differences?
   Does the collision endpoint's handling of other terminal failures need sensitivity work?
3. **Estimation:** Are sampler diagnostics, independent agreement, predictive checks,
   prior sensitivity and the small simulation-coverage check adequately interpreted?
4. **Design integrity:** Are development admission, pre-outcome geometry amendments,
   fresh condition-specific scenarios and randomized arm order clear and defensible?
   Is there evidence of leakage, selective exclusion or unsupported independence?
5. **Mechanism:** Does the matched ensemble isolate the uncertainty term? Are generic
   budget limits, inflation ambiguity, trajectory variability and success-conditioned
   summaries disclosed sufficiently?
6. **Contribution and scope:** Is the contribution useful and accurately positioned
   against [related work](../../paper/literature-review.md), given the modest model,
   staged hazards, single simulator/workstation and absent physical validation?
7. **Reproducibility:** Can the compact evidence reproduce the primary contrast?
   Which additional raw traces or recordings are needed before accepting the claims?

## Returning feedback

Give each comment a page/section or file reference, reasoning, requested change and
severity (blocking, major, minor, editorial). State the scope actually reviewed,
conflicts of interest, and one recommendation: ready; minor revision; major revision;
or insufficient evidence. Original feedback and responses will be retained in
[the disposition ledger](review-disposition.md). No approval is pre-filled.

GitHub supplies code and compact evidence. The original core DOI remains
10.5281/zenodo.22181941; it does not identify the new follow-up archive. The 13.2 GB
follow-up evidence and posterior traces remain local, without an external archive.
Request their transfer from the author if needed for deeper review.
