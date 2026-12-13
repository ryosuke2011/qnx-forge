# QNX Forge - verification results (2026-12-11, QNX 8.0 QEMU x86_64 guest;
# 2026-12-12 brush-up: third-party set grows to three projects,
# HTML reports, full portfolio re-verified - last section)

Forge was run end-to-end (build -> boot -> deploy -> test ->
report) against three projects. Reports are committed under each
project's forge-report/ directory (report.json + REPORT.md).

| Project | Verdict | Exit | Guest tests |
|---------|---------|------|-------------|
| qnx-watchdog (WatchdogMgr) | PASS | 0 | healthy-feeds, hang-miss-detected, status-table - all PASS |
| qnx-pulseguard (PulseGuard) | PASS | 0 | normal-72-exact, no-false-alarm - all PASS |
| demo-broken (negative control) | FAIL | 1 | sanity-check PASS, intentional-failure FAIL - caught |

The negative control matters: a pipeline that cannot fail is a
rubber stamp. Forge exits nonzero and reports FAIL when any guest
test fails, and also when the build fails or no result lines are
produced.

## Brush-up (2026-12-11): a third-party project, verified both ways

The audit's point was that Forge had only ever verified its own
family. It has now run a project it did not grow up with: the
**upstream libzmq 4.3.5 test suite** (someone else's code,
someone else's tests), wrapped as qnx-zeromq/forge-project -
12 test programs across the inproc / tcp / ipc transports plus
core behaviour tests, staged from the binaries that the suite's
own guest runner had already passed 27/27.

| Project | Verdict | Exit | Guest tests |
|---------|---------|------|-------------|
| qnx-zeromq/forge-project (upstream libzmq) | PASS | 0 | 12/12 upstream tests PASS |
| qnx-zeromq/forge-project-broken (negative control) | FAIL | 1 | 12 PASS + test_stream_broken FAIL - corrupted artifact caught |
| qnx-pulseguard (re-run, extended guest test) | PASS | 0 | 6 checks: normal-72-exact, no-false-alarm, arrest-asystole, arrest-not-leadoff, leadoff-detected, leadoff-not-asystole - all PASS |

The broken twin is the same suite plus one deliberately
corrupted binary (ELF header overwritten - a stand-in for a
corrupted deployment). Forge reported FAIL with exit code 1 and
named the failed test; the 12 genuine tests still passed, so the
FAIL is attributable to exactly the injected fault.

Report contents (per run): stage timings, SHA-256 + size of every
built artifact, per-test results, console transcript tail. The
hashes pin *which binaries* produced the results.

## Bugs Forge's own development caught
1. The guest shell prints no fresh prompt on a new console
   connection until input arrives - the driver now sends a newline
   before waiting for the prompt.
2. Serial-console marker race: the shell echoes the input line, so
   a naive end-marker appears in the echo *before* the command
   runs, truncating capture. Forge splits the marker string in the
   sent line ("FORGE-END-""TAG") so only real output contains the
   contiguous marker.
3. Long console lines garble in the guest shell's line editor:
   the libzmq project's one-line deploy command (~1,100 chars,
   14 artifacts) came back with BEL/backspace noise and a
   truncated filename ("test_pair_in"), and the deploy timed
   out. Forge now deploys in chunks of 6 files per command.
   Found by the brush-up run above; the same run passes with
   the chunked deploy.

## Brush-up wave 2 (2026-12-12): three third-party projects, HTML reports, full portfolio re-verified

**Third-party set: 1 -> 3 projects.** Forge has now verified
two more codebases it did not grow up with, both wrapped as
Forge projects in `third-party/` and inventoried in
THIRD-PARTY-CANDIDATES.md:

| Project | Verdict | Guest tests |
|---|---|---|
| BearSSL 0.6 (qnx-bearssl wrapper) | PASS | 4/4: testx509 53/53 cases, mutual-TLS handshake, certless client rejected, testcrypto cross-family subset (20 suites) |
| zlib 1.3.1 (third-party/zlib-forge) | PASS | 3/3: version banner, upstream example suite (rc=0), minigzip round-trip |
| upstream libzmq (re-run, current library) | PASS | 12/12 |

zlib was fetched as the pristine v1.3.1 tarball from the
upstream GitHub mirror (SHA-256 recorded in
`third-party/SHA256SUMS`); the Forge build stage compiles it
with the SDP toolchain, so the verification covers the build,
not just prebuilt binaries. BearSSL's full testcrypto (99
suites) takes 428 s in this guest and exceeds the 300 s test
budget, so its Forge gate runs a named 20-suite subset and
the full run stands as standalone evidence in the BearSSL
entry's logs - the split is documented in both places.

**Negative controls re-verified**: demo-broken FAILs on its
intentional-failure check; the corrupted libzmq twin FAILs
on test_stream_broken with the 12 genuine tests passing.

**HTML reports**: every run now also writes `report.html`
(single self-contained file, no external references) next to
report.json / REPORT.md, and `--html-only` regenerates it
from an existing report without a guest run.

**Full portfolio re-verified in this wave** (all PASS):
PulseGuard 9/9, CellGuard BMS 14/14, WatchdogMgr 10/10
(swarm raised to 64 clients, chaos soak 180 s), BearSSL 4/4,
libzmq 12/12, zlib 3/3.

## Wave 3 (2026-12-13): the evidence, indexed (documentation only)

No new guest runs in this wave. What changed is reachability
of the existing evidence - the final audit's remaining Forge
deduction was that the portfolio claim ("Forge produced every
entry's report") was prose, with no per-report links from
Forge itself:

- README's "Verified" section is now an evidence index: one
  row per verified project (the five portfolio entries, the
  three third-party codebases, both negative controls), each
  linking the committed report.html (browser-rendered) and
  report.json in the project's own repository. All links were
  checked: seven of eight resolve; the exception was BearSSL,
  whose report existed only in the local BearSSL tree (the
  public bearssl-qnx repo carries no forge-report/ directory,
  so the BearSSL Devpost page's own "Forge report" link
  currently 404s). The BearSSL report is therefore now also
  committed here, under third-party/bearssl-forge/, next to
  zlib's, and the index links that copy.
- README gained a pipeline diagram (host stages vs. guest
  stages, from DESIGN.md's architecture).
- dashboard/index.html was refreshed from the 2026-12-11
  first-run numbers to the 2026-12-12 re-verification numbers
  (PulseGuard 9/9, CellGuard 14/14, WatchdogMgr 10/10,
  BearSSL 4/4, zlib 3/3) and is linked from the README.
- Unchanged, stated plainly: external adoption is still zero;
  the third-party rows are libraries Forge verified, not
  users of Forge.

## Wave 4 (2026-12-13): the king's live surface, reproduced (documentation only)

No new guest runs in this wave either (the shared guest was
locked by a parallel task; the one host-side mechanic relied
on below, `--html-only` regeneration, was re-verified against
a copy of demo-broken: exit 0, report.html regenerated).
Remedied the same day in Wave 5 below: the codelab has since
been walked end to end in the guest, every checkpoint checked.
What changed is the *surface* a reviewer lands on, following
the pattern of the category's top entry (a live page + a
stepped codelab):

- evidence/index.html: the evidence index as a single
  self-contained page — verdict cards in result sentences
  (libzmq 12/12, BearSSL 4/4, zlib 3/3, both negative controls
  caught), the full per-report link table, and how to re-check
  any of it. Linked from the README; designed to be the
  Devpost "Try it out" target once GitHub Pages is enabled.
- CODELAB.md: the stepped walkthrough — prerequisites,
  contract, --html-only re-render, the demo-broken negative
  control, the zlib run, your own project — with a checkpoint
  per step and a troubleshooting table built from the failure
  modes qnxforge.py actually has (90 s boot wait, 300 s test
  budget, chunked deploy, the no-Makefile build failure).
- README: an "Evidence map for reviewers" at the top (claim →
  evidence file), an "Evidence of QNX use" table (QNX element
  → where Forge depends on it → file), and a "How AI was used"
  section separating the human's contract and evidence rules
  from the AI agent's implementation and run execution.
- Unchanged, stated plainly: external adoption is still zero.

## Wave 5 (2026-12-13): the codelab, walked end to end in the guest

The Wave 4 caveat is closed. CODELAB.md was executed from
Step 1 to Step 6 against the real guest (already-running QEMU
reused via the serial socket; `--vm-dir` pointed at the actual
image directory), with guest.lock held for the whole run and
released after. Full transcript: CODELAB-RUN-2026-12-13.log.

- Step 1, prerequisites: SDP env script, QEMU 8.2.2,
  Python 3.12.3, `ifs.bin` + `disk-qemu.vmdk` all present.
- Step 2, contract: the three result names
  (`zlib-example-suite`, `zlib-version-banner`,
  `minigzip-roundtrip`) read off the zlib guest-test.sh.
- Step 3, `--html-only`: exit 0, and the regenerated
  report.html is byte-identical to the committed file.
- Step 4, negative control: exit 1, verdict FAIL with
  `sanity-check` PASS and `intentional-failure` FAIL —
  the checkpoint exactly. The fresh report overwrote
  demo-broken/forge-report/.
- Step 5, zlib: exit 0, verdict PASS, the same three results
  all PASS, artifacts pinned by SHA-256 in report.json. The
  first pass reused the existing `build/` (make no-op), so
  the step was run a second time after `make clean`: the
  qcc build ran end to end (4.07 s) and the guest still
  reported PASS 3/3. The fresh report overwrote
  third-party/zlib-forge/forge-report/.
- Step 6, own project: a scratch two-file project (qcc
  Makefile + guest-test.sh, kept outside the repo) verified
  on its first run — exit 0, `myproj-hello` PASS.
- Defects found: none. No Forge code changes were needed;
  every checkpoint in the codelab matched as written.

## Wave 6 (2026-12-13): SQLite 3.50.0 — a fourth third-party codebase

Target selection: the final6 audit named breadth as the
remaining tie-breaker against the category leader. SQLite was
the first-choice candidate: the official QNX port recipe
already exists (qnx-ports/build-files, `ports/sqlite`), pinned
to 3.50.0, and the recipe's own published test evidence is
fuzz-only (`test.result`: fuzzcheck 46,391 tests / 0 errors,
sessionfuzz 339 cases / 0 crashes) — no deterministic
functional verification of the ported build. Full rationale
and scope cut: `third-party/sqlite-forge/README.md`.

- Build: official amalgamation (sqlite.org,
  sqlite-amalgamation-3500000.zip, sha256 in
  `third-party/SHA256SUMS`) compiled with the recipe's define
  set verbatim from `ports/sqlite/common.mk`, plus
  `SQLITE_ENABLE_PREUPDATE_HOOK` (upstream configure enables
  it automatically with `--enable-session`; without it the
  session code does not compile — found by a failed link of
  the shell on the first host build). Artifacts:
  `build/sqlite3`, `build/libsqlite3.a`, SHA-256-pinned in
  the report.
- Test: 21 named checks through the upstream shell in the
  guest (version banner; recipe compile options read back via
  `PRAGMA compile_options`; DDL/DML; JOIN+aggregate; COMMIT/
  ROLLBACK; savepoint; index plan; trigger; view over CTE;
  window functions; UPSERT; FK and CHECK enforcement; generated
  column; JSON; FTS5; RTREE; string/math; DBSTAT; SOUNDEX;
  WAL). Expected values were reproduced beforehand with the
  host's independent sqlite3 (3.45.1) running the identical
  SQL. **Verdict: PASS, 21/21.** Raw transcript:
  `third-party/sqlite-forge/guest-run-2026-12-13.log`;
  report in `third-party/sqlite-forge/forge-report/`.
- Harness bug found and fixed on the way (ours, not
  SQLite's): the first Forge run scored 20/21 because the
  compile-options check queried the table-valued
  `pragma_compile_options` by a column name it does not expose
  to a named SELECT (the identical query fails the same way on
  the host build). The check now greps the `PRAGMA
  compile_options;` output for the recipe's six defining
  lines; the guest's actual option list was inspected and
  matches the recipe set in full.
- Not run, deliberately: upstream's Tcl suite (needs a
  testfixture/Tcl build for the target; the recipe does not
  run it either) and fuzzcheck (needs the source tree's fuzz
  corpus; the recipe's published fuzz result stands).
- Environment incidents during this run, for the record: the
  guest lock was held by a parallel task for ~15 minutes
  (waited, per protocol); the QEMU binary had vanished again
  (VM replacement) and was restored by installing
  qemu-system-x86 8.2.2 via apt using a private state
  directory, because the shared apt update was stuck and /tmp
  (512 MiB tmpfs) filled during a first attempt.
