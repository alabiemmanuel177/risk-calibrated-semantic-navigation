#!/usr/bin/env bash
# Reboot only after a kernel-confirmed unrecovered AMDGPU failure.
set -euo pipefail

readonly RCN_REPO="${RCN_RECOVERY_REPO:-/home/eao/risk-calibrated-nav}"
readonly RCN_STATE_DIR="${RCN_RECOVERY_STATE_DIR:-/home/eao/.local/state/rcn-confirmatory}"
readonly RCN_ARMED_FILE="$RCN_STATE_DIR/armed"
readonly RCN_HISTORY_FILE="$RCN_STATE_DIR/reboot-history"
readonly RCN_LOCK_FILE="$RCN_STATE_DIR/recovery.lock"
readonly RCN_EVENTS_FILE="${RCN_RECOVERY_EVENTS_FILE:-$RCN_REPO/results/raw/confirmatory/recovery_events.jsonl}"
readonly RCN_COOLDOWN_SECONDS="${RCN_RECOVERY_COOLDOWN_SECONDS:-900}"
readonly RCN_WINDOW_SECONDS="${RCN_RECOVERY_WINDOW_SECONDS:-86400}"
readonly RCN_MAX_REBOOTS="${RCN_RECOVERY_MAX_REBOOTS:-4}"
readonly RCN_KERNEL_SINCE="${RCN_RECOVERY_KERNEL_SINCE:--30min}"
readonly RCN_FATAL_PATTERN='GPU Recovery Failed|ASIC reset failed|GPU mode2 reset failed|Mode2 reset failed|Ring [^ ]+ reset failed'

mkdir -p "$RCN_STATE_DIR" "$(dirname "$RCN_EVENTS_FILE")"
exec 9>"$RCN_LOCK_FILE"
flock -n 9 || exit 0

recovery_now="${RCN_RECOVERY_NOW:-$(date +%s)}"
recovery_utc="$(date --utc --date="@$recovery_now" +%Y-%m-%dT%H:%M:%SZ)"
recovery_boot_id="$(sed -n '1p' /proc/sys/kernel/random/boot_id 2>/dev/null || printf unknown)"

record_event() {
  local action="$1"
  local reason="$2"
  printf '{"utc":"%s","boot_id":"%s","action":"%s","reason":"%s"}\n' \
    "$recovery_utc" "$recovery_boot_id" "$action" "$reason" >>"$RCN_EVENTS_FILE"
}

if ! command -v grep >/dev/null 2>&1; then
  rm -f "$RCN_ARMED_FILE"
  record_event "suppressed" "recovery_dependency_missing_grep"
  exit 1
fi

kernel_failure=""
kernel_scan_status=0
if [[ -n "${RCN_KERNEL_LOG_FILE:-}" ]]; then
  if kernel_failure="$(grep -E -i "$RCN_FATAL_PATTERN" "$RCN_KERNEL_LOG_FILE" 2>/dev/null)"; then
    :
  else
    kernel_scan_status=$?
  fi
else
  if ! kernel_log="$(journalctl -k -b --since="$RCN_KERNEL_SINCE" --no-pager -o cat 2>/dev/null)"; then
    rm -f "$RCN_ARMED_FILE"
    record_event "suppressed" "recovery_kernel_log_unavailable"
    exit 1
  fi
  if kernel_failure="$(grep -E -i "$RCN_FATAL_PATTERN" <<<"$kernel_log")"; then
    :
  else
    kernel_scan_status=$?
  fi
fi

# grep returns 1 for a valid scan with no match and >1 for an actual scan error.
if (( kernel_scan_status > 1 )); then
  rm -f "$RCN_ARMED_FILE"
  record_event "suppressed" "recovery_kernel_scan_failed"
  exit 1
fi

if [[ -z "$kernel_failure" ]]; then
  rm -f "$RCN_ARMED_FILE"
  record_event "stopped" "campaign_failed_without_unrecovered_gpu_signature"
  exit 0
fi

touch "$RCN_HISTORY_FILE"
history_tmp="$(mktemp "$RCN_STATE_DIR/reboot-history.XXXXXX")"
recovery_cutoff=$((recovery_now - RCN_WINDOW_SECONDS))
recovery_last=0
recovery_count=0
while IFS= read -r history_timestamp; do
  [[ "$history_timestamp" =~ ^[0-9]+$ ]] || continue
  (( history_timestamp >= recovery_cutoff )) || continue
  printf '%s\n' "$history_timestamp" >>"$history_tmp"
  recovery_last="$history_timestamp"
  recovery_count=$((recovery_count + 1))
done <"$RCN_HISTORY_FILE"
mv "$history_tmp" "$RCN_HISTORY_FILE"

if (( recovery_count >= RCN_MAX_REBOOTS )); then
  rm -f "$RCN_ARMED_FILE"
  record_event "suppressed" "gpu_reboot_limit_reached"
  exit 0
fi

if (( recovery_last > 0 && recovery_now - recovery_last < RCN_COOLDOWN_SECONDS )); then
  rm -f "$RCN_ARMED_FILE"
  record_event "suppressed" "gpu_reboot_cooldown_active"
  exit 0
fi

printf '%s\n' "$recovery_now" >>"$RCN_HISTORY_FILE"
touch "$RCN_ARMED_FILE"
record_event "reboot_requested" "kernel_confirmed_unrecovered_amdgpu_failure"
sync

if [[ "${RCN_RECOVERY_DRY_RUN:-0}" == "1" ]]; then
  exit 0
fi

if ! systemctl --no-block reboot; then
  rm -f "$RCN_ARMED_FILE"
  record_event "suppressed" "reboot_authorization_failed"
  exit 1
fi
