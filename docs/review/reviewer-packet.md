# External/supervisor review packet

## Review status

Prepared: 2026-08-30. **No external review has yet been received.** A named reviewer and
permission to contact them are required before that deliverable can be marked complete.

## Materials

- Technical manuscript: `paper/manuscript.md` and PDF
- Protocol and amendments: `docs/protocol.md`, `docs/preregistration.md`, and v2.1/v2.2
  release amendments
- Key confirmatory table: `results/derived/confirmatory/tables/table0_confirmatory_key_results.md`
- Full disclosures: `paper/disclosures.md`
- Literature/novelty review: `paper/literature-review.md`
- Release specification: `release/README.md` and `release/DATASET.md`
- Reproduction entry point: `make analyse`

## Questions for the reviewer

1. Are H1/H3 described as supported and H2/H4 as unsupported everywhere, without
   converting null evidence into a safety claim?
2. Is the novelty claim sufficiently narrow relative to calibration, semantic costmap,
   traversability, and risk-aware navigation literature?
3. Are the diagonal-Gaussian model, simulation-only scope, absolute ECE, low mutual
   information, hazard ecology, GEE failure, and execution deviations prominent enough?
4. Are the hierarchical collision model and SPL noninferiority analysis technically clear?
5. Could an independent reader follow the data inventory and `make analyse` path without
   accidentally pooling pilot data?
6. Which venue is the best fit, and what venue-specific related work is missing?

## Requested disposition format

For each comment, label it `blocking`, `major`, `minor`, or `editorial`. Record the response
and changed file/line in `docs/review/review-disposition.md`. Preserve disagreements rather
than deleting the original review.

## Invitation draft

Subject: Request for technical review — calibrated uncertainty and navigation safety

> I have completed a preregistered ROS 2/Gazebo study testing whether calibrated semantic
> uncertainty improves closed-loop navigation under distribution shift. The main result is
> mixed and deliberately conservative: calibration and clean SPL criteria pass, while the
> collision-reduction and severity-interaction hypotheses do not. Would you be willing to
> review the attached manuscript and reproducibility packet, focusing on statistical claim
> alignment, novelty positioning, and limitations? A concise review against the six
> questions in the packet would be especially useful.
