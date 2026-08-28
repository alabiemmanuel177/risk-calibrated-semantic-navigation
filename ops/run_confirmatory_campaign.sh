#!/usr/bin/env bash
# Persistent, resumable launcher for the frozen confirmatory campaign.
set -euo pipefail

readonly RCN_REPO="/home/eao/risk-calibrated-nav"
readonly RCN_MANIFEST="$RCN_REPO/manifests/confirmatory.csv"
readonly RCN_RESULTS="$RCN_REPO/results/raw/confirmatory"
readonly RCN_EXPECTED_MANIFEST_SHA="6de6fb3a4538a57ab05e6dc1eeb63f2bd2e6e21e3660f1a4aa1fed205dec5dc5"
readonly RCN_STATE_DIR="${RCN_RECOVERY_STATE_DIR:-/home/eao/.local/state/rcn-confirmatory}"
readonly RCN_ARMED_FILE="$RCN_STATE_DIR/armed"
readonly RCN_ROCM_SMI="${RCN_ROCM_SMI:-/opt/rocm/bin/rocm-smi}"

log() {
  printf 'rcn-confirmatory: %s\n' "$*"
}

fail() {
  log "preflight failed: $*"
  return 1
}

cd "$RCN_REPO"

actual_manifest_sha="$(sha256sum "$RCN_MANIFEST" | awk '{print $1}')"
[[ "$actual_manifest_sha" == "$RCN_EXPECTED_MANIFEST_SHA" ]] || \
  fail "confirmatory manifest hash changed"

dirty_paths="$(git status --porcelain=v1 --untracked-files=all -- \
  . ':(exclude)results/exclusions.log')"
[[ -z "$dirty_paths" ]] || fail "source tree is dirty outside results/exclusions.log"

available_kib="$(df --output=avail "$RCN_REPO" | awk 'NR == 2 {print $1}')"
[[ "$available_kib" =~ ^[0-9]+$ ]] || fail "could not measure NVMe free space"
(( available_kib >= 50 * 1024 * 1024 )) || fail "less than 50 GiB free on the NVMe"

[[ -x "$RCN_ROCM_SMI" ]] || fail "rocm-smi is unavailable"
timeout 20 "$RCN_ROCM_SMI" --showproductname >/dev/null 2>&1 || \
  fail "GPU health query failed"

mkdir -p "$RCN_STATE_DIR" \
  "$RCN_RESULTS" \
  "$RCN_REPO/results/bag_scratch/confirmatory" \
  "$RCN_REPO/results/bags/confirmatory"

# The service owns this marker while work is intended to survive a host restart.
# A clean finish removes it. A non-GPU failure is disarmed by the recovery unit.
touch "$RCN_ARMED_FILE"

# shellcheck disable=SC1091
source "$RCN_REPO/scripts/env.sh"
export RCN_BAG_ROOT="$RCN_REPO/results/bag_scratch/confirmatory"
export RCN_BAG_ARCHIVE_ROOT="$RCN_REPO/results/bags/confirmatory"
export PYTHONUNBUFFERED=1

if [[ "${RCN_PREFLIGHT_ONLY:-0}" == "1" ]]; then
  log "preflight passed"
  exit 0
fi

set +e
python3 -m experiment_controller.run_campaign \
  --manifest "$RCN_MANIFEST" \
  --results "$RCN_RESULTS" \
  --workers 6 \
  --domain-base 60
campaign_status=$?
set -e

if (( campaign_status == 0 )); then
  rm -f "$RCN_ARMED_FILE"
  log "manifest complete; automatic continuation disarmed"
fi

exit "$campaign_status"
