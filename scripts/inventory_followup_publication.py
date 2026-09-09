#!/usr/bin/env python3
"""Bind the local publication and source package to the sealed follow-up evidence."""
import argparse
import json
import subprocess
from pathlib import Path

from inventory_limitations_resolution import digest

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / 'results/derived/limitations_resolution_2026_09_08'
OUT = DERIVED / 'publication_inventory.json'
TOP = {'analysis', 'rcn', 'src', 'scripts', 'configs', 'extensions', 'tests',
       'docs', 'paper', 'portfolio', 'release'}
ROOT_FILES = {'README.md', 'CHANGELOG.md', 'CITATION.cff', 'Makefile', '.gitattributes'}
LOGS = ['limitations_final_tests.log', 'limitations_complete_verification.log',
        'limitations_release_verification.log']


def candidates():
    names = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT
    ).decode().split('\0')
    paths = set()
    for name in names:
        if not name:
            continue
        relative = Path(name)
        if relative.parts[0] not in TOP and name not in ROOT_FILES and not name.startswith('requirements'):
            continue
        if any(part in {'.git', '__pycache__'} for part in relative.parts):
            continue
        path = ROOT / relative
        if path.is_file() and not path.is_symlink():
            paths.add(path)
    paths.add(DERIVED / 'evidence_inventory.json')
    paths.update(ROOT / 'results/logs' / name for name in LOGS)
    return sorted(paths)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        record = json.loads(OUT.read_text())
        assert set(record['files']) == {str(p.relative_to(ROOT)) for p in candidates()}, 'Publication/source file set changed'
        for name, expected in record['files'].items():
            path = ROOT / name
            assert path.stat().st_size == expected['bytes'] and digest(path) == expected['sha256'], name
        print(f"Verified {len(record['files']):,} local publication/source files")
        return
    if OUT.exists():
        raise SystemExit('Publication inventory exists; verify instead of silently resealing')
    if not (DERIVED / 'evidence_inventory.json').exists():
        raise SystemExit('Seal the completed evidence first')
    entries = {str(p.relative_to(ROOT)): {'bytes': p.stat().st_size, 'sha256': digest(p)} for p in candidates()}
    record = {'scope': 'Local source/publication package and validation logs, bound to the completed evidence inventory. Does not identify an external publication or a root Git commit.',
              'files': entries, 'total_bytes': sum(v['bytes'] for v in entries.values())}
    temporary = OUT.with_suffix('.tmp.json')
    temporary.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    temporary.replace(OUT)
    print(f"Sealed {len(entries):,} local publication/source files")


if __name__ == '__main__':
    main()
