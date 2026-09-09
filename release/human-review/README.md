# Compact human-review evidence

Start with [the review guide](../../docs/review/reviewer-packet.md). The downloadable
ZIP preserves repository-relative paths; extract it and run commands from its root.
It includes the revised paper, disclosures, historical and prospective plans,
review form, both supplied anonymous reviews, point-by-point response, compact result JSON
and a 2,592-row episode CSV. The new sensitivities remain separate from frozen results.

## Independent arithmetic check

The compact environment is explicitly pinned in `requirements-review.txt` (NumPy
2.4.4 and SciPy 1.18.0), tested with Python 3.12.3. It needs neither ROS nor the full
posterior-sampling environment. Create it from the extracted packet or checkout:

```bash
python3 -m venv .venv-review
source .venv-review/bin/activate
python -m pip install -r requirements-review.txt
python scripts/verify_human_review_package.py
```

On Windows, activate with `.venv-review\Scripts\activate` instead. SciPy computes the
Student-t critical value; it is not hard-coded. To reproduce the new post-review
sensitivities, run `python analysis/39_reviewer_sensitivity.py`. This writes only the
separate reviewer-results directory and leaves the primary study unchanged.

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

The supplied second-round anonymous review recommends **Accept** and considers the
first-round concerns resolved. Both review texts and receipt records are included;
identity and provenance have not been independently verified. This is not a journal
editorial decision. The first-round response and verification record preserve their
then-pending status as historical records. The manuscript and analyses are unchanged
from the reviewed revision. The blank form remains available for any further review.
