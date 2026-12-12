# QNX Forge

One command takes a QNX project from source to a verified guest
test report:

    python3 qnxforge.py --project ~/qnx-watchdog --name qnx-watchdog

## Prerequisites

- QNX SDP 8.0 installed at `~/qnx800` (override with `--sdp`).
- A QEMU guest directory (default `~/qnx-vm`, override with
  `--vm-dir`) holding a `mkqnximage`-built x86_64 image:
  `output/ifs.bin` and `output/disk-qemu.vmdk`. Forge boots it
  with QEMU user-mode networking (the guest fetches deployed
  files from the host at `10.0.2.2`) and drives it over a serial
  console on the Unix socket `/tmp/qnx-serial.sock`. If a guest
  is already running on that socket, Forge reuses it.
- `python3` and `qemu-system-x86_64` on the host.

Stages: **build** (make under the SDP environment, SHA-256 of
every artifact) -> **boot** (QEMU guest, reused if already up) ->
**deploy** (binaries + test script fetched into the guest, in
chunks - the guest shell garbles very long console lines) ->
**test** (the project's `guest-test.sh` runs inside the guest,
driven over the serial console) -> **report** (`forge-report/
report.json` + `REPORT.md` + `report.html`).

The HTML report is a single self-contained page (no external
resources) with the stage results, per-test results, artifact
sizes and SHA-256 hashes, and log excerpts. It can be regenerated
from an existing `report.json` without building or booting:

    python3 qnxforge.py --project ~/qnx-watchdog --html-only

Every run emits one, and the reports are committed with each
project under its `forge-report/` directory. A committed sample
from Forge's own latest run is in this repository:
[forge-report/report.html](forge-report/report.html).

## The contract

A project provides `guest-test.sh`, executed in the guest after
deployment. It prints `FORGE-RESULT: PASS <name>` /
`FORGE-RESULT: FAIL <name>` lines. Forge's exit code is 0 only if
the build succeeds, at least one result line exists, and every
result is PASS - so Forge drops straight into CI, and a failing
project cannot produce a green report (see the bundled
`demo-broken` negative control, and RESULTS.md).

## Verified

End-to-end PASS reports against two real QNX projects
(WatchdogMgr and PulseGuard) and a correct FAIL against the
deliberately broken demo - all on a QNX 8.0 QEMU guest.
Forge has also verified **third-party** projects it did not
grow up with: the upstream libzmq 4.3.5 test suite
(qnx-zeromq/forge-project, 12/12 tests PASS), BearSSL 0.6
(4/4 PASS), and zlib 1.3.1 (3/3 PASS) - and correctly FAILed
the negative controls (the broken demo and the libzmq twin
with one deliberately corrupted binary). All five portfolio
entries were re-verified on 2026-12-12: PulseGuard 9/9,
CellGuard 14/14, WatchdogMgr 10/10, BearSSL 4/4, libzmq 12/12
- all PASS. See RESULTS.md.
