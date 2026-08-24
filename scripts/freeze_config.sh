#!/usr/bin/env bash
# Computes and records the hashes that every result row must resolve to.
# Run before any campaign. Output goes to manifests/<name>.lock.json
set -euo pipefail
cd "$(dirname "$0")/.."
NAME="${1:?usage: freeze_config.sh <campaign-name>}"

hash_of() { [ -e "$1" ] && (find "$1" -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1) || echo "missing"; }

python3 - "$NAME" <<'PY'
import hashlib, json, subprocess, sys, pathlib, datetime
name = sys.argv[1]
def tree_hash(p):
    p = pathlib.Path(p)
    if not p.exists(): return "missing"
    h = hashlib.sha256()
    for f in sorted(p.rglob("*")):
        if f.is_file():
            h.update(f.relative_to(p).as_posix().encode())
            h.update(f.read_bytes())
    return h.hexdigest()
lock = {
    "campaign": name,
    "frozen_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "commit_sha": subprocess.run(["git","rev-parse","HEAD"],capture_output=True,text=True).stdout.strip() or "uncommitted",
    "dirty": bool(subprocess.run(["git","status","--porcelain"],capture_output=True,text=True).stdout.strip()),
    "configs_hash": tree_hash("configs"),
    "src_hash": tree_hash("src"),
    "analysis_hash": tree_hash("analysis"),
}
if lock["dirty"]:
    print("REFUSING: working tree is dirty. Commit before freezing.", file=sys.stderr)
    sys.exit(1)
out = pathlib.Path("manifests")/f"{name}.lock.json"
out.write_text(json.dumps(lock, indent=2)+"\n")
print(f"wrote {out}")
print(json.dumps(lock, indent=2))
PY
