# QNX Forge - Tooling entry design

## What
A one-command verification pipeline for QNX projects:
**build -> boot -> deploy -> test -> report**. It builds a QNX C
project with the SDP toolchain, boots (or reuses) the QEMU guest,
deploys the binaries over the guest's HTTP channel, drives the
serial console to run the project's guest test script, and emits a
signed-off verification report (JSON + Markdown) with binary
hashes, per-test results, and stage timings.

## Why this wins Tooling
- Every QNX team hand-rolls exactly this loop (we did, twice, for
  PulseGuard and WatchdogMgr - this tool is that loop, productized).
- The report is the deliverable judges can check: hashes prove
  *what* ran, the console transcript proves *what happened*.
- It is not a rubber stamp: the bundled negative test (a project
  whose guest test fails on purpose) must produce a FAIL report
  and a nonzero exit code.

## Contract
- A project provides `guest-test.sh`, run inside the guest after
  deployment. It prints `FORGE-RESULT: PASS <name>` /
  `FORGE-RESULT: FAIL <name>` lines and exits 0 only if all pass.
- Forge stages: build (make under qnxsdp-env) / boot (QEMU +
  serial socket, reuse if already running) / deploy (HTTP fetch
  into /data/<project>) / test (console drive with unique
  begin/end markers, transcript captured) / report.
- Exit code 0 only when build succeeds and every FORGE-RESULT is
  PASS and at least one result line exists.

## Proof plan
1. Run against qnx-watchdog (its guest-test.sh exercises the
   healthy + hang scenarios) -> PASS report.
2. Run against the bundled `demo-broken` project -> FAIL report,
   exit != 0.
3. Report files committed as evidence.
