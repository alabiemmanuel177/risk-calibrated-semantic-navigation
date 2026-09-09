#!/usr/bin/env python3
"""Export compact review evidence and a checksummed attachment; never alter raw data."""
import csv
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'release/human-review'
D = ROOT / 'results/derived/limitations_resolution_2026_09_08'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((D / 'prospective_outcomes.json').read_text())
    assert report['status'] == 'complete' and report['valid_episodes'] == 2592
    manifest = json.loads((D / 'prospective_manifest.json').read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    fields = ['index', 'arm', 'map_id', 'route_id', 'shift_family', 'severity', 'seed',
              'run_id', 'collision', 'success', 'terminal_state', 'path_length_m',
              'duration_s', 'spl', 'minimum_clearance_m', 'hazard_sha256',
              'source_commit', 'finished_sha256', 'measurement_sha256']
    with (OUT / 'followup_episodes.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for index, cell in enumerate(manifest['cells']):
            directory = ROOT / 'results/raw/prospective_followup_2026_09_08/attempts' / f'cell{index:04d}'
            path = directory / 'finished.json'
            record = json.loads(path.read_text())
            assert record['cell'] == cell and record['event'] == 'finished'
            summary = record['summary']
            row = {**cell, **summary, 'index': index,
                   'source_commit': record['source']['commit_sha'],
                   'finished_sha256': digest(path),
                   'measurement_sha256': digest(directory / 'measurements.json')}
            row['collision'] = int(row['collision'])
            row['success'] = int(row['success'])
            writer.writerow({key: row[key] for key in fields})
    paths = [ROOT / name for name in [
        'paper/risk-calibrated-semantic-navigation.pdf', 'paper/manuscript.md',
        'paper/disclosures.md', 'paper/literature-review.md', 'paper/supplementary-review.md',
        'paper/posterior-clock-validation.md', 'paper/limitations-resolution.md',
        'paper/reviewer-revision.md', 'requirements-review.txt',
        'docs/preregistration.md', 'docs/protocol.md', 'docs/release_amendment_v3_0.md',
        'docs/release_amendment_v2_1.md', 'docs/release_amendment_v2_2.md',
        'docs/review/reviewer-packet.md', 'docs/review/human-review-form.md',
        'docs/review/review-invitation.md', 'docs/review/review-disposition.md',
        'docs/review/limitations-resolution-completion.md',
        'docs/review/remaining-limitations-plan.md',
        'docs/review/reviewer-revision-plan.md', 'docs/review/response-to-reviewer.md',
        'docs/review/received/anonymous-review-2026-09-09.md',
        'docs/review/received/anonymous-review-round2-2026-09-09.md',
        'analysis/39_reviewer_sensitivity.py', 'analysis/40_make_reviewer_report.py',
        'rcn/__init__.py', 'rcn/review_sensitivity.py',
        'scripts/verify_human_review_package.py',
        'release/human-review/README.md', 'release/human-review/followup_episodes.csv',
        'results/derived/confirmatory/tables/table0_confirmatory_key_results.md',
        'results/derived/supplementary_2026_09_08/corrected_navigation_reporting.json',
    ]]
    paths += sorted((ROOT / 'paper/figures').glob('*.png'))
    paths += [D / name for name in [
        'prospective_manifest.json', 'prospective_outcomes.json', 'final_verification.json',
        'same_frame_penalty.json', 'development_admission.json',
        'polya_gamma/validation_summary.json', 'polya_gamma/independent_agreement.json',
        'polya_gamma/original_fe1.json', 'polya_gamma/original_fe2.json', 'polya_gamma/original_fe4.json',
    ]]
    paths += [ROOT/'results/derived/reviewer_revision_2026_09_09'/name
              for name in ['sensitivity.json', 'nav2_mechanism_audit.json', 'review_receipt.json', 'review_receipt_round2.json', 'verification.json']]
    entries = {str(p.relative_to(ROOT)): {'sha256': digest(p), 'bytes': p.stat().st_size} for p in paths}
    inventory = OUT / 'package-manifest.json'
    inventory.write_text(json.dumps({
        'status': 'Supplied second-round anonymous review recommends Accept; editorial acceptance not recorded',
        'scope': 'Compact review attachment; raw recordings and posterior draws are retained locally, not included',
        'original_data_doi': '10.5281/zenodo.22181941',
        'followup_archive_doi': None,
        'files': entries,
    }, indent=2, sort_keys=True) + '\n')
    archive = ROOT / 'release/human-review-2026-09-09.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as bundle:
        for path in [*paths, inventory]:
            bundle.write(path, str(path.relative_to(ROOT)))
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
    print(f'Prepared {len(entries)} checksummed files and 2,592 episode rows; ZIP {archive.stat().st_size:,} bytes')


if __name__ == '__main__':
    main()
