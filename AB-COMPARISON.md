# A/B comparison: the hand-rolled loop vs one Forge command

Measured 2026-12-13 on this host, against the team's real
`third-party/zlib-forge` project (upstream zlib 1.3.1; guest tests:
`zlib-example-suite`, `zlib-version-banner`, `minigzip-roundtrip`).
Every number below is from a run that actually happened that day;
the raw logs and the machine-emitted reports are in
[`ab-comparison/`](ab-comparison/). Nothing is estimated except
where a line is explicitly marked *derived*.

## The two procedures

**A — manual (the pre-Forge hand loop), 10 operator steps**

1. `. ~/qnx800/qnxsdp-env.sh && make` in the project
2. Inspect artifacts (`ls -l build/`, `sha256sum` the three files)
3. Start a host HTTP server in the project directory (port 8899)
4. Boot QEMU by hand (the full command line from the BearSSL
   codelab) and watch the console until the guest can actually
   fetch — see "guest readiness" below
5. On the guest console: `mkdir -p /data/zlib-forge`
6. Type the deploy: four `curl -O` fetches from the host server
7. `chmod +x` the deployed files
8. Run `sh guest-test.sh`
9. Read the output, extract the result lines, write the verdict
   down by hand
10. Stop the HTTP server

**B — Forge, 1 step**

```
python3 qnxforge.py --project third-party/zlib-forge \
    --name zlib-forge --vm-dir ~/workspace/hackathon-relate/qnx-env/vm
```

Precondition applied to every run (not timed for either side):
`make clean` first, so both build from the same tree state. For
the manual run the guest's `/data/zlib-forge` was also deleted
beforehand, so a failed deploy could not silently fall back to
previously deployed files.

## Guest readiness (measured first, because both sides depend on it)

Polling a freshly booted guest every few seconds with the real
primitives (mkdir on the guest disk, ping, an HTTP fetch):

| Time after QEMU start | disk (mkdir) | ping 10.0.2.2 | HTTP fetch |
|---|---|---|---|
| 5.0 s | cannot execute yet | cannot execute yet | cannot execute yet |
| 8.5 s | cannot execute yet | cannot execute yet | cannot execute yet |
| 16.3 s | OK | failing | connection refused |
| 32.6 s | OK | failing | connection refused |
| 38.2 s | OK | OK | **OK** |

A shell prompt — even the "Startup complete" banner — precedes
real network readiness by roughly 30 s on this guest image. The
manual procedure's boot step therefore includes the operator
polling the fetch itself until it succeeds; that wait is inside
the 35.1 s boot figure below, not hidden outside the timing.

## Results

### A — manual, cold guest: PASS, 60.2 s, 10 steps

| Step | Time |
|---|---|
| build (source SDP env + make) | 12.38 s |
| inspect artifacts | 0.01 s |
| start HTTP server | 1.09 s |
| boot QEMU + readiness wait | 35.11 s |
| guest mkdir | 1.09 s |
| guest deploy (4 fetches + `ls -l`) | 6.43 s |
| guest chmod | 0.83 s |
| guest test | 3.20 s |
| collect + transcribe verdict | 0.10 s |
| stop HTTP server | 0.01 s |
| **Total** | **60.24 s** |

Verdict: 3/3 PASS, read off the console output and transcribed
by the operator (`ab-comparison/manual-zlib-verdict.txt`).
Deployed files verified against the host build by size
(97,952 / 128,332 / 93,960 B — exact match, raw log).

*Derived:* the same procedure against an already-warm guest is
60.24 − 35.11 = **25.1 s** (total minus the boot step; the other
nine steps are guest-state independent).

### B — Forge, cold guest: FAIL (a real Forge defect, found by this comparison)

Exit 1, wall 21.7 s. Stage record from
`ab-comparison/forge-zlib-cold-report.json`: build OK (11.78 s),
**boot declared OK after 7.3 s** — Forge's boot probe accepts a
shell prompt as readiness — then **deploy FAILED** (the guest
could not fetch yet, see the readiness table), the test stage
never ran a test (`cd: /data/zlib-forge - No such file or
directory`), verdict FAIL.

Forge's boot probe is prompt-only. On this guest image that
fires ~30 s before the guest can actually fetch, so a cold-start
Forge run races its own deploy. (The team's held-out evaluation
driver documents the same lesson and probes functionally —
`mkdir` on the guest disk; Forge does not, yet.)

### B — Forge, warm guest, first attempt (~30 s after that boot): FAIL

Exit 1, wall 10.3 s (`forge-zlib-warm-attempt1-report.json`).
The deploy chunk still caught the tail of the readiness lag, so
`deploy.ok = false`; the test stage then ran against previously
deployed, bit-identical artifacts and reported 3/3 PASS — **and
Forge still returned FAIL**, because its verdict requires the
deploy stage to have succeeded too.

This is the sharpest contrast in the comparison: the manual
procedure's verdict step (read the output, count PASS lines)
would have called this run a PASS. Forge's gate refused a green
report for a run whose deployment never completed.

### B — Forge, warm guest: PASS

Guest fully warm (up for minutes), clean build first:

| | Wall | Build stage | Boot stage | Test stage | Verdict |
|---|---|---|---|---|---|
| clean build | **24.17 s** | 12.34 s | reused, 0.01 s | 3.90 s, 3/3 PASS | PASS, exit 0 |
| incremental build | **10.77 s** | 0.29 s | reused, 0.02 s | 3.39 s, 3/3 PASS | PASS, exit 0 |

(`forge-zlib-warm-cleanbuild-report.json`,
`forge-zlib-warm-report.json`.)

## Reading the comparison honestly

- On a warm guest with the same clean build, wall time is a
  wash: Forge 24.2 s vs the manual loop's derived 25.1 s. Forge
  is **not** faster at the work itself — the build and the guest
  test dominate both, identically.
- What Forge removes is the other nine steps: no QEMU command
  line to remember, no server to start and stop, no console
  typing (with its long-line garbling), no verdict transcribed
  by eye. One command, and the output is a machine-readable
  report pinning every artifact by SHA-256 — the manual run's
  "report" is a hand-written verdict line and a console log.
- What the manual loop handled better, this once: cold start.
  The operator waited for the guest to be *actually* ready;
  Forge's prompt-only boot probe does not, and its cold run
  failed because of it. That defect is recorded above with its
  measurements, not smoothed over.

## Discarded attempts (kept, not hidden)

Four earlier manual attempts on 2026-12-13 were discarded before
the clean run above: two raced the guest boot (commands typed
into a guest whose disk was not mounted yet; one "passed"
against stale previously deployed files and was thrown out for
exactly that reason), and the later ones exposed a corrupted
VMDK descriptor on the shared guest disk (extent line truncated;
all qnx6 mounts failing). The raw disk was backed up first
(md5-verified copy in `qnx-env/vm/backup-2026-12-13/`) and the
descriptor rewritten to the standard monolithicFlat form, after
which the guest booted healthy and stayed healthy for every run
above. Two attempts' logs are kept in `ab-comparison/` as
`manual-zlib-attempt2-*` and `manual-zlib-attempt4-*`.

Environment note: the QEMU binary was absent from this host at
the start of the session (the VM had been replaced);
`qemu-system-x86` 8.2.2 was installed via apt to restore the
toolchain before any of the runs above.

## Follow-up (same day): the cold-start defect, fixed and re-measured

The defect recorded above — Forge's prompt-only boot probe racing
its own deploy on a cold guest — has been fixed in `qnxforge.py`,
and the cold run re-measured.

**Diagnosis.** `stage_boot` accepted a shell prompt as readiness.
On this guest image the prompt precedes a working HTTP fetch by
roughly 30 s (readiness table above: fetch first OK at 38.2 s),
so the cold run declared boot OK at 7.3 s, the deploy's fetches
were refused, and the run failed with no test executed (exit 1,
21.7 s). The same lag also bit a *reused* guest in the warm
attempt 1 above: reuse only proves the console answers, not that
the guest can fetch.

**Fix.** `stage_boot` now follows the prompt check with a
functional probe over the deploy path itself
(`probe_fetch_ready`): Forge serves a probe file from a temporary
host HTTP server on the run's own port and has the guest fetch it
with `curl http://10.0.2.2:<port>/forge-probe.txt`, polling every
few seconds for up to 90 s. Boot is OK only when a fetch actually
succeeds. The probe runs for both fresh boots and reused guests,
and the temporary server is shut down before the deploy stage
binds the port. Nothing else changed: the deploy gate and the
verdict rule are untouched.

**After — cold guest, clean build, re-measured.** Guest stopped
first, `make clean` first, same command as section B:

| Stage | Result |
|---|---|
| build | OK, 4.00 s |
| boot | OK, 16.25 s — of which the fetch-ready probe took 14.75 s, polling through refused fetches until one succeeded |
| deploy | OK, 4 files |
| test | 3/3 PASS, 0.58 s |
| **verdict** | **PASS, exit 0, wall 23.3 s** |

(`ab-comparison/forge-zlib-cold-fixed-report.json`.) On this
boot the guest became fetch-ready sooner than the 38.2 s worst
case in the readiness table; the point of the probe is that it
waits for the fetch itself, however long a given boot takes,
instead of trusting the prompt.

**Warm regression check.** Guest fully warm, clean build first:
PASS, exit 0, wall 7.45 s; boot reused with the probe succeeding
on its first attempt (0.86 s), build 3.53 s, test 3/3 PASS in
0.47 s (`forge-zlib-warm-fixed-report.json`). Stage times in
this session ran faster than in the morning's session (host load
differs); the verdict behaviour is what the fix had to preserve
on warm — and did — and repair on cold — and did.
