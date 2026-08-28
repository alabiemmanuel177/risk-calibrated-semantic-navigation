# Confirmatory campaign operations

The protected campaign runs as the persistent user `rcn-confirmatory.service`. User
lingering is enabled on this host, so it starts during boot without a graphical login.
It always uses the frozen `manifests/confirmatory.csv`, six workers, ROS domains 60–65,
and the NVMe-backed bag roots inside this repository. The controller's exact-key resume logic
skips every immutable result, including invalid rows, and runs only incomplete keys.

## Automatic host recovery

The service remains fail-stop. Any failed campaign invokes a separate recovery check:

- A normal invalid, dirty-tree refusal, preflight failure, or other failure disarms
  boot continuation and does not reboot the host.
- A reboot is requested only when the current boot's kernel journal contains an
  unrecovered AMDGPU reset signature such as `GPU Recovery Failed` or
  `ASIC reset failed`.
- Reboot requests have a 15-minute cooldown and a hard ceiling of four in any rolling
  24-hour window. Reaching either guard disarms continuation for manual inspection.
- The armed marker survives an unexpected power loss. A healthy boot therefore resumes
  incomplete keys automatically. Clean manifest completion removes the marker.
- Recovery decisions are appended to
  `results/raw/confirmatory/recovery_events.jsonl`; system output is available through
  `journalctl --user -u rcn-confirmatory.service` and
  `journalctl --user -u rcn-confirmatory-recover.service`.

The boot preflight verifies the immutable manifest hash, a clean source tree except for
the append-only exclusion ledger, at least 50 GiB of NVMe space, and a bounded successful
ROCm GPU query before any key can be claimed.

## Operator controls

Inspect without changing state:

```bash
systemctl --user status rcn-confirmatory.service
journalctl --user -u rcn-confirmatory.service -n 100 --no-pager
```

Stop and prevent continuation:

```bash
systemctl --user stop rcn-confirmatory.service
rm -f ~/.local/state/rcn-confirmatory/armed
```

Arm and start after a documented manual recovery:

```bash
install -m 0640 /dev/null ~/.local/state/rcn-confirmatory/armed
systemctl --user start rcn-confirmatory.service
```

## Codex terminal convenience

GNOME autostart opens a terminal after graphical login and invokes `codex resume` with
the recorded session UUID. This does not control the campaign and is intentionally not
required for unattended execution. If Codex authentication or networking is not ready,
the terminal stays open with the error while the system service continues independently.
