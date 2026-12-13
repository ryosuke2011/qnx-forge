# QNX Forge

One command takes a QNX project from source to a verified guest
test report:

    python3 qnxforge.py --project ~/qnx-watchdog --name qnx-watchdog

## Evidence map for reviewers

Every claim this page makes, and the file that proves it:

| Claim | Evidence |
|---|---|
| One command runs build → boot → deploy → test → report | `qnxforge.py` (the five stage functions); any `forge-report/report.json` shows all five stage records with timings |
| Exit 0 **only** when the build succeeds, at least one result line exists, and every result is PASS | The verdict logic in `qnxforge.py`; `demo-broken/forge-report/report.json` — FAIL verdict, exit 1, on a project whose only fault is one intentional FAIL line |
| A corrupted binary is caught, not rubber-stamped | The libzmq corrupted-twin report: 12 PASS + `test_stream_broken` FAIL, exit 1 ([HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/zeromq-qnx/blob/main/forge-project-broken/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/zeromq-qnx/blob/main/forge-project-broken/forge-report/report.json)) |
| Forge verified code it did not grow up with | `third-party/zlib-forge/forge-report/report.json` (zlib 1.3.1, 3/3, from the pristine tarball whose SHA-256 is in `third-party/SHA256SUMS`); libzmq 12/12, BearSSL 4/4 and SQLite 3.50.0 21/21 reports in the index below |
| Every other entry this team submitted had its guest test report produced by Forge | The evidence index below — each report committed in that project's own repository; the same index as a standalone page: [evidence/index.html](evidence/index.html) |
| A report pins *which binaries* produced the results | `artifacts[]` in any `report.json` (SHA-256 + size per artifact); regenerate the HTML from the JSON alone with `python3 qnxforge.py --project <project> --html-only` and compare |
| The walkthrough a reviewer can follow end to end | [CODELAB.md](CODELAB.md) — prerequisites to a PASS report, with a checkpoint per step, starting from the negative control |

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

```mermaid
flowchart LR
    subgraph HOST["Host"]
        CLI["qnxforge.py<br/>one command"]
        BUILD["build<br/>make under the SDP env<br/>SHA-256 of every artifact"]
        REP["report<br/>report.json + REPORT.md<br/>+ self-contained report.html"]
        CLI --> BUILD
    end
    subgraph GUEST["QNX 8.0 QEMU guest (x86_64)"]
        DEP["deploy<br/>guest fetches binaries +<br/>guest-test.sh over HTTP"]
        TST["test<br/>guest-test.sh runs;<br/>FORGE-RESULT lines decide"]
        DEP --> TST
    end
    BUILD -->|"boot (or reuse) guest"| DEP
    TST -->|"serial console:<br/>transcript captured"| REP
```

Exit code 0 requires all three: build OK, at least one result
line, every result PASS. Anything else is a FAIL report with a
nonzero exit - that is what makes the report evidence rather
than a rubber stamp (see the negative controls in the table
below).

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

## Evidence of QNX use

Forge is a host tool, and it is honest about where QNX enters:
nothing is claimed here that is not in the code.

| QNX element | How Forge depends on it | Where |
|---|---|---|
| QNX SDP 8.0 environment (`qnxsdp-env.sh`) | The build stage sources it before running the project's `make`, so artifacts are built with the target toolchain, not the host's | `qnxforge.py`, build stage |
| `qcc` target compiler (`gcc_ntox86_64`) | The verified projects' Makefiles compile with it | `third-party/zlib-forge/Makefile` (`CC = qcc -Vgcc_ntox86_64`) |
| `mkqnximage`-built guest image (`output/ifs.bin`, `output/disk-qemu.vmdk`) | The boot stage boots exactly this image under QEMU — or reuses a live guest already answering on the serial socket | `qnxforge.py`, boot stage; Prerequisites |
| QNX 8.0 (Neutrino) guest runtime | `guest-test.sh` executes inside the guest, in `/data/<project>`; its `FORGE-RESULT` lines are the verdict input | `qnxforge.py`, test stage; `demo-broken/guest-test.sh` |
| Serial console (QEMU unix socket `/tmp/qnx-serial.sock`) | The only control channel: Forge drives the guest shell and captures the transcript through it, with split begin/end markers so shell echo cannot fake a result boundary | `qnxforge.py`, `Console` class; RESULTS.md, bug 2 |
| QEMU user-mode networking (guest → host `10.0.2.2`) | The deploy stage: the guest `curl`s the built artifacts and `guest-test.sh` from Forge's host HTTP server, in chunks of 6 files (long console lines garble in the guest shell's line editor) | `qnxforge.py`, deploy stage; RESULTS.md, bug 3 |

## How AI was used

The division of labour, stated plainly:

- **The human author** chose the problem (productize the
  hand-rolled build/boot/test loop this team kept rewriting),
  set the acceptance contract — the exit-code semantics above,
  and the rule that a pipeline that cannot fail is worthless,
  which is why the two negative controls are mandatory parts of
  the evidence, not decoration — and set the evidence rules in
  SCORE-100.md (numbers only from committed reports). The
  author reviewed every run's report before it was committed.
- **The AI coding agent (Claude, Anthropic)**, working under
  that direction, implemented `qnxforge.py`, the HTML report
  renderer and the dashboard, wrote the documentation
  (including this page and CODELAB.md), and executed the
  verification runs.
- **Where the results come from:** every number in this README
  and in RESULTS.md was measured on the QNX 8.0 guest during an
  actual Forge run and is transcribed from the machine-emitted
  `report.json` files. The reports are program output, not
  narration — re-render any of them with `--html-only` and
  compare.

## Verified - the evidence index

Forge is the verification pipeline behind this team's whole
QNX portfolio: **every other entry's guest test report was
produced by Forge**, and the reports are committed in each
project's own repository, next to the code they verify. The
2026-12-12 re-verification wave re-ran all of them end to end
(build -> boot -> deploy -> test -> report) on a QNX 8.0 QEMU
guest. Each row links the actual report - the rendered HTML
opens in a browser, the JSON is the machine-readable original
(stage timings, SHA-256 + size of every artifact, per-test
results, console transcript tail).

| Project | What it is | Verdict | Guest tests | Report |
|---|---|---|---|---|
| PulseGuard | Robotics & Medical entry | PASS | 9/9 | [HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/pulseguard-qnx/blob/main/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/pulseguard-qnx/blob/main/forge-report/report.json) |
| CellGuard BMS | Automotive & Mobility entry | PASS | 14/14 | [HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/cellguard-qnx/blob/main/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/cellguard-qnx/blob/main/forge-report/report.json) |
| WatchdogMgr | Low-level Software entry | PASS | 10/10 | [HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/watchdogmgr-qnx/blob/main/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/watchdogmgr-qnx/blob/main/forge-report/report.json) |
| BearSSL 0.6 | Ports entry; also a third-party codebase | PASS | 4/4 (testx509 53/53 cases, mutual-TLS accept + certless reject, testcrypto subset) | [HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/qnx-forge/blob/main/third-party/bearssl-forge/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/qnx-forge/blob/main/third-party/bearssl-forge/forge-report/report.json) |
| libzmq 4.3.5 | Third-party: upstream test suite, wrapped as a Forge project | PASS | 12/12 | [HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/zeromq-qnx/blob/main/forge-project/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/zeromq-qnx/blob/main/forge-project/forge-report/report.json) |
| zlib 1.3.1 | Third-party: pristine upstream tarball (SHA-256 recorded), compiled by Forge's build stage | PASS | 3/3 | [HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/qnx-forge/blob/main/third-party/zlib-forge/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/qnx-forge/blob/main/third-party/zlib-forge/forge-report/report.json) |
| SQLite 3.50.0 | Third-party: official amalgamation (SHA-256 recorded), built with the qnx-ports recipe's own define set; 21-check deterministic SQL battery through the upstream shell (the recipe's published evidence is fuzz-only) | PASS | 21/21 | [HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/qnx-forge/blob/main/third-party/sqlite-forge/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/qnx-forge/blob/main/third-party/sqlite-forge/forge-report/report.json) |
| demo-broken | Negative control (bundled in this repo) | **FAIL, exit 1 - caught** | intentional-failure FAIL, sanity-check PASS | [HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/qnx-forge/blob/main/demo-broken/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/qnx-forge/blob/main/demo-broken/forge-report/report.json) |
| libzmq corrupted twin | Negative control: same suite, one binary's ELF header overwritten | **FAIL, exit 1 - caught** | 12 PASS + test_stream_broken FAIL | [HTML](https://htmlpreview.github.io/?https://github.com/ryosuke2011/zeromq-qnx/blob/main/forge-project-broken/forge-report/report.html) / [JSON](https://github.com/ryosuke2011/zeromq-qnx/blob/main/forge-project-broken/forge-report/report.json) |

The BearSSL report is committed in this repository (under
`third-party/bearssl-forge/`) because the BearSSL entry's own
repository does not carry its `forge-report/` directory; the
other reports live in their own projects' repositories, as
linked. Every link into another repository above was checked
to resolve when this index was written; the links into this
repository point at the files committed alongside the index.

The same index as a standalone page for reviewers is
[evidence/index.html](evidence/index.html) — verdict cards,
the full report table, and how to re-check any of it. Once
GitHub Pages is enabled for this repository (source: `main`,
root) it is live at
https://ryosuke2011.github.io/qnx-forge/evidence/ ; until
then it renders through the same htmlpreview route as the
reports:
https://htmlpreview.github.io/?https://github.com/ryosuke2011/qnx-forge/blob/main/evidence/index.html

A summary view of the same results is in
[dashboard/index.html](dashboard/index.html) (sortable table;
open it through the same htmlpreview route as the reports).
Full run history, the bugs Forge's own development caught, and
the honest limits are in RESULTS.md. What Forge has *not* done
is also stated there and in SCORE-100.md: no external user has
run it on their own project yet - the third-party rows above
are libraries Forge verified, not adopters of Forge.
