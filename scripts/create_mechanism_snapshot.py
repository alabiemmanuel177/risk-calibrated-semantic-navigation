#!/usr/bin/env python3
"""Create a clean, local Git snapshot for the isolated development experiment."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    if args.out.exists():
        raise SystemExit('Snapshot destination must not exist')
    files = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT
    ).decode().split('\0')
    roots = {'src', 'rcn', 'configs', 'models', 'manifests'}
    selected = [p for p in files if p and (
        p.split('/')[0] in roots or p.startswith('data/development/dev_00/')
        or p.startswith('extensions/research1_mechanism_audit/') or p in {
            '.gitignore', 'scripts/env.sh', 'scripts/run_mechanism_pilot.py',
            'analysis/15_confirmatory_navigation.py', 'docs/review/supplementary-analysis-plan.md',
            'docs/review/posterior-clock-validation-plan.md',
        })]
    args.out.mkdir(parents=True)
    hashes = {}
    for name in sorted(selected):
        source, target = ROOT / name, args.out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        hashes[name] = hashlib.sha256(source.read_bytes()).hexdigest()
    (args.out / 'snapshot_sources.json').write_text(json.dumps(hashes, sort_keys=True, indent=2)+'\n')
    subprocess.run(['git', 'init', '-q', str(args.out)], check=True)
    subprocess.run(['git', 'add', '.'], cwd=args.out, check=True)
    subprocess.run(['git', '-c', 'user.name=Research snapshot', '-c', 'user.email=snapshot@localhost',
                    '-c', 'commit.gpgsign=false', 'commit', '-qm', 'Isolated development mechanism experiment'],
                   cwd=args.out, check=True)
    print(subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=args.out, text=True).strip())


if __name__ == '__main__':
    main()
