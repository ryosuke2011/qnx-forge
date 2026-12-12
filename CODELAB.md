# QNX Forge codelab — from clone to a verified guest test report

A step-by-step walk through Forge's whole loop: **build → boot →
deploy → test → report**, on a QNX 8.0 QEMU guest. You will first
make Forge *fail* a project on purpose (the negative control), then
make it verify a real third-party library (zlib 1.3.1, bundled in
this repository), then point it at a project of your own.

Every step has a **checkpoint**: the exact output or file that
proves the step worked. If a checkpoint does not match, the
troubleshooting table at the end names the likely cause.

Time: ~15 minutes, most of it the guest runs.

---

## Step 0 — What Forge is, in one paragraph

A project gives Forge two things: a `Makefile` whose build leaves
its binaries in `build/`, and a `guest-test.sh` that runs inside
the QNX guest and prints `FORGE-RESULT: PASS <name>` /
`FORGE-RESULT: FAIL <name>` lines. Forge builds the project under
the QNX SDP toolchain, boots (or reuses) a QEMU guest, deploys the
binaries into the guest, runs the script over the serial console,
and writes a report (`forge-report/report.json` + `REPORT.md` +
`report.html`). Forge's exit code is **0 only if** the build
succeeds, at least one result line exists, and every result is
PASS. Anything else is a FAIL report with a nonzero exit.

## Step 1 — Prerequisites

You need, on the host:

- QNX SDP 8.0 (default location `~/qnx800`)
- a QEMU guest directory holding a `mkqnximage`-built x86_64
  image: `output/ifs.bin` and `output/disk-qemu.vmdk`
  (default `~/qnx-vm`)
- `python3` and `qemu-system-x86_64`

Check them:

```sh
ls ~/qnx800/qnxsdp-env.sh
qemu-system-x86_64 --version | head -1
python3 --version
ls ~/qnx-vm/output/ifs.bin ~/qnx-vm/output/disk-qemu.vmdk
```

If your SDP or guest directory lives elsewhere, pass `--sdp` /
`--vm-dir` to every Forge command below (the examples use the
defaults).

**Checkpoint:** all four commands succeed. Forge sources
`qnxsdp-env.sh` itself for the build stage, so you do *not* need
to set up the SDP environment in your shell first.

## Step 2 — Get the code and read the contract

```sh
git clone https://github.com/ryosuke2011/qnx-forge.git
cd qnx-forge
cat third-party/zlib-forge/guest-test.sh
```

The zlib wrapper's test script is the contract in miniature: it
runs the deployed binaries inside the guest and turns what they
print into three result lines — `zlib-example-suite`,
`zlib-version-banner`, `minigzip-roundtrip`.

**Checkpoint:** you can name, from the script alone, the three
`FORGE-RESULT` names a successful run must report. (They are the
three names above; step 5 compares them against the real report.)

## Step 3 — Re-render a committed report (no guest needed)

Reports are evidence only if they can be re-read. The HTML report
is generated from `report.json` by Forge itself; regenerate it
without building or booting anything:

```sh
python3 qnxforge.py --project third-party/zlib-forge --html-only
```

**Checkpoint:** the command prints
`FORGE HTML: zlib-forge -> .../third-party/zlib-forge/forge-report/report.html`
and exits 0. Open that `report.html`: it renders the committed run —
verdict **PASS**, 3/3 results — from the JSON alone. This is also
how you re-check any report in the
[evidence index](evidence/index.html): the numbers on the page
come from the JSON, not from prose.

## Step 4 — Negative control: make Forge fail, on purpose

`demo-broken/` is a bundled project whose guest test fails
deliberately. A pipeline that cannot fail is a rubber stamp, so
this is the first real run:

```sh
python3 qnxforge.py --project demo-broken --name demo-broken
echo "exit=$?"
```

What happens: Forge builds (a no-op Makefile), boots the guest
(or reuses the one already on the serial socket
`/tmp/qnx-serial.sock`), deploys `guest-test.sh`, and runs it.

**Checkpoint:** `exit=1`, and `demo-broken/forge-report/REPORT.md`
shows verdict **FAIL** with two results — `sanity-check` PASS and
`intentional-failure` FAIL. The committed copy of this report is
in `demo-broken/forge-report/` if you want to compare before you
run.

## Step 5 — A real verification: zlib 1.3.1 from the pristine tarball

`third-party/zlib-forge/` wraps the upstream zlib 1.3.1 sources in
`third-party/zlib/` (tarball SHA-256 recorded in
`third-party/SHA256SUMS`). Its Makefile compiles the library, the
upstream `example` test program, and `minigzip` with
`qcc -Vgcc_ntox86_64` — so this run verifies the *build* as well
as the tests:

```sh
python3 qnxforge.py --project third-party/zlib-forge --name zlib-forge
echo "exit=$?"
```

**Checkpoint:** `exit=0`, and
`third-party/zlib-forge/forge-report/report.json` has
`"verdict": "PASS"` with exactly the three results you named in
step 2, all PASS. The same JSON lists every deployed artifact
with its size and SHA-256 — the hashes pin *which binaries*
produced the results — plus stage timings and the tail of the
guest console transcript. (The committed report from the
2026-12-12 re-verification wave shows PASS 3/3.)

## Step 6 — Point Forge at your own project

Your project needs the two contract files:

1. A `Makefile` whose default target builds with the SDP
   toolchain (Forge runs `make` after sourcing `qnxsdp-env.sh`)
   and leaves every file to deploy in `build/`.
2. A `guest-test.sh` that assumes it starts in
   `/data/<name>` inside the guest (Forge deploys it there and
   `chmod +x`es it and the artifacts), runs your tests, and
   prints one `FORGE-RESULT:` line per check. Look at
   `demo-broken/guest-test.sh` for the minimal shape and
   `third-party/zlib-forge/guest-test.sh` for a real one.

Then:

```sh
python3 qnxforge.py --project <your-project> --name <your-name>
```

**Checkpoint:** exit 0 and a PASS report under
`<your-project>/forge-report/` — or a FAIL report that names the
failing check, which is Forge working as designed.

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `boot failed: guest did not reach a shell prompt in 90 s` | The guest image did not boot, or another QEMU already holds `/tmp/qnx-serial.sock`. Check `output/ifs.bin` exists in `--vm-dir`; if a stale QEMU is running, stop it and retry — Forge reuses a *responsive* guest but cannot take over a dead socket. |
| Build stage FAIL | Forge runs `make` under `qnxsdp-env.sh`; reproduce by hand: `. ~/qnx800/qnxsdp-env.sh && make -C <project>`. The report's build `log_tail` shows the failing lines. (Forge run against a directory with no Makefile fails exactly this way — that is the report committed at this repo's root.) |
| Deploy stage FAIL (`rc=` not 0) | The guest fetches artifacts with `curl` from the host at `10.0.2.2:<port>` (default port 8901). Make sure nothing else on the host holds that port (`--port` overrides it) and the guest reached a shell prompt. Deploy runs in chunks of 6 files: the guest shell's line editor garbles very long lines, a bug Forge's own development caught and fixed this way. |
| Test stage FAIL with no result lines | `guest-test.sh` printed no `FORGE-RESULT:` lines — a report requires at least one. Check the transcript tail in `report.json`: usually the script errored before its first echo (wrong working directory assumption, missing file). |
| Test stage times out (300 s) | The guest test budget is 300 s. BearSSL's full `testcrypto` (99 suites, 428 s in this guest) exceeds it — that project's Forge gate runs a named 20-suite subset and keeps the full run as standalone evidence. Split or subset your suite the same way. |
| Report exists but verdict is FAIL on a "good" project | Read the per-test results first, then the transcript tail. Forge fails the run if *any* result is FAIL, the build fails, or no result lines exist — by design. |

## Where the evidence lives

- [evidence/index.html](evidence/index.html) — every report Forge
  has produced for this team's portfolio, indexed with links.
- [RESULTS.md](RESULTS.md) — run history and the bugs Forge's own
  development caught.
- [dashboard/index.html](dashboard/index.html) — the same results
  as a sortable run-history page.
