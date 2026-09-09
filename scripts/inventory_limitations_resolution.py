#!/usr/bin/env python3
"""Seal or verify completed follow-up evidence without changing experiment files."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / 'results/derived/limitations_resolution_2026_09_08'
INVENTORY = DERIVED / 'evidence_inventory.json'
RAW_NAMES = ['followup_development_2026_09_08', 'prospective_followup_2026_09_08']


def digest(path):
    hasher = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            hasher.update(block)
    return hasher.hexdigest()


def files():
    roots = [DERIVED, *[ROOT / 'results/raw' / name for name in RAW_NAMES]]
    for root in roots:
        for path in sorted(root.rglob('*')):
            if not path.is_file() or path.is_symlink():
                continue
            if any(part in {'.git', '__pycache__'} for part in path.relative_to(root).parts):
                continue
            if path in {INVENTORY, INVENTORY.with_suffix('.tmp.json'),
                        DERIVED / 'publication_inventory.json', DERIVED / 'publication_inventory.tmp.json'}:
                continue
            # Supervisor status and reporting logs may change after the evidence is sealed.
            if root.name == 'prospective_followup_2026_09_08' and path.parent == root:
                if path.name == 'finalization_state.json' or path.suffix == '.log':
                    continue
            yield path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        record = json.loads(INVENTORY.read_text())
        current = {str(path.relative_to(ROOT)) for path in files()}
        assert current == set(record['files']), 'Evidence file set changed'
        for name, expected in record['files'].items():
            path = ROOT / name
            assert path.stat().st_size == expected['bytes'] and digest(path) == expected['sha256'], name
        print(f"Verified {len(current):,} evidence files")
        return
    if INVENTORY.exists():
        raise SystemExit('Inventory already exists; verify it instead of silently resealing changed evidence')
    outcomes = json.loads((DERIVED / 'prospective_outcomes.json').read_text())
    if outcomes['status'] != 'complete' or outcomes['valid_episodes'] != 2592:
        raise SystemExit('Cannot seal an incomplete experiment')
    entries = {}
    for path in files():
        before = path.stat()
        checksum = digest(path)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise RuntimeError(f'Evidence changed during hashing: {path}')
        entries[str(path.relative_to(ROOT))] = {'bytes': after.st_size, 'sha256': checksum}
    record = {
        'scope': 'Completed follow-up raw and derived evidence, including failed development attempts and sampler traces; publication files require a separate final artifact inventory',
        'exclusions': 'Symlinks, Git internals, Python caches, this inventory, mutable finalizer state and top-level prospective reporting logs. Source bundles, runtime binaries and per-attempt process logs are included.',
        'files': entries,
        'total_bytes': sum(value['bytes'] for value in entries.values()),
    }
    temporary = INVENTORY.with_suffix('.tmp.json')
    temporary.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    temporary.replace(INVENTORY)
    print(f"Sealed {len(entries):,} evidence files ({record['total_bytes']:,} bytes)")


if __name__ == '__main__':
    main()
