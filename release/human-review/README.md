# Compact human-review evidence

Start with [the review guide](../../docs/review/reviewer-packet.md). The downloadable
ZIP preserves repository-relative paths; extract it and run commands from its root.
It includes the 24-page paper, disclosures, historical and prospective plans,
review form, invitation draft, compact result JSON and a 2,592-row episode CSV.

## Independent arithmetic check

With Python 3 and SciPy available:

```bash
python3 scripts/verify_human_review_package.py
```

The verifier checks attachment hashes, unique episodes and manifest cell identity,
terminal outcomes, 864 pairs and 48 map clusters. It independently reconstructs the
equal-map difference, Student-t interval and five-point benefit decision from the CSV.
This does not rerun sensors, posterior sampling or the simulator.

CSV fields preserve execution index, arm, map, route, condition, seed, run ID,
collision, success, terminal state, path length, duration, SPL and LiDAR clearance.
Binary fields are 0/1. Distances are metres and duration is seconds. The hazard hash,
frozen source commit, finished-record hash and measurement-record hash connect each
row to the local archived evidence. Hash linkage is not a substitute for obtaining
and inspecting that evidence. False arrival, planner failure and timeout are valid
terminal outcomes; they are not exclusions.

## Data availability and version boundaries

GitHub includes source, fixed configs, independently generated maps, compact reports,
scenario specifications and evidence inventories. Raw recordings, large NPZ posterior
draws and redundant generated geometry files remain in the local archive, not Git.
The follow-up evidence inventory describes 125,529 files (13,173,608,056 bytes).
The original 1 TB recording corpus is also separate from this small review packet.
An independent raw-data or sampler audit requires transfer arrangements with the author.

The DOI 10.5281/zenodo.22181941 identifies the original core dataset, not the new
follow-up. No new archive DOI or independent review is claimed. Full verifiers such
as verify_limitations_resolution.py require the locally retained raw data and traces;
the compact verifier above is the check supported by a GitHub-only checkout.

The earlier publication_inventory.json records the pre-review local workspace,
including unrelated local Research 3 edits. That historical snapshot was preserved
locally in release/artifacts/pre-review-local-source-2026-09-09.tar.gz before preparing
this packet. It is not the manifest of the pushed commit. The research source push
excludes those unrelated edits. Use this packet's package-manifest.json for its
contents and Git's commit identity for the pushed source revision. The raw/derived
evidence inventory itself is unchanged.

The PDF and original completion notes preserve the pre-push local-stage statements.
This GitHub review revision makes the paper and compact evidence available with the
source; it does not imply a new raw-data deposit or peer-reviewed publication.

## Feedback

Complete docs/review/human-review-form.md. The reviewer chooses scope and conclusion;
no findings or approvals have been pre-filled. The invitation is a draft for the
author to send, not evidence that anyone has been contacted.
