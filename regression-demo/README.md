# Regression demo: Forge catches a real defect in a real project

The bundled `demo-broken` control proves Forge *can* fail — but
its failure is planted: one script that prints a FAIL line. This
demo shows the other kind of catching: a one-line regression in
the team's own WatchdogMgr supervisor (`project/` is a copy of
the `qnx-watchdog` project; the original was not touched), found
by the project's own guest test suite, reported by name.

## The defect

In `src/wdog.c`, the feed handler `io_write` re-arms a client's
deadline on every feed. The regression drops the budget term:

```c
-        c->deadline_ns = mono_ns() + c->budget_ns;
+        c->deadline_ns = mono_ns(); /* REGRESSION DEMO: budget term dropped */
```

Every feed now leaves the client already overdue, so the 5 ms
supervision tick counts a miss after almost every feed — the
supervisor cries wolf continuously instead of only when a client
actually hangs. Full diff: [`defect.patch`](defect.patch).

## What Forge reported

Both runs: `python3 qnxforge.py --project regression-demo/project
--name qnx-watchdog` on the QNX 8.0 guest, 2026-12-13.

| | Broken (defect applied) | Fixed (defect reverted) |
|---|---|---|
| Verdict | **FAIL, exit 1** | **PASS, exit 0** |
| Guest tests | 2/10 PASS | 10/10 PASS |
| Failed by name | `healthy-feeds`, `hang-miss-detected`, `swarm-peak-64-clients`, `swarm-hang-misses-exact`, `swarm-all-departed-accounted`, `chaos-no-false-detections`, `chaos-no-duplicate-misses`, `chaos-accounting-match` | — |
| Chaos soak (180 s) | misses **3,369** vs 80 expected; 138 false detections; 80 duplicate misses | misses **80** = exactly the 80 hangers; 0 false; 0 duplicates |
| `wdog` binary SHA-256 | `7c2245f73beda601…` | `e3b6a4b09e552865…` |

The two tests that still passed on the broken build are
instructive: `status-table` (the table renders regardless) and
`chaos-no-missed-detections` (an over-detecting supervisor
misses nothing — it detects everything, including 138 clients
that never hung).

Full machine-emitted reports, exactly as Forge wrote them:
[`report-broken/`](report-broken/) and
[`report-fixed/`](report-fixed/) (`report.json` / `report.html`
/ `REPORT.md` each). Run logs: `forge-broken-stdout.log`
(exit 1, 218.6 s wall), `forge-fixed-stdout.log` (exit 0,
208.8 s wall — the 180 s chaos soak dominates both).

## Reproduce it

```sh
cd regression-demo/project
patch -p1 < ../defect.patch          # apply the regression
python3 ../../qnxforge.py --project . --name qnx-watchdog \
    --vm-dir ~/workspace/hackathon-relate/qnx-env/vm
# -> FORGE FAIL, exit 1, 8 named tests FAIL (report in forge-report/)
patch -R -p1 < ../defect.patch       # revert
python3 ../../qnxforge.py --project . --name qnx-watchdog \
    --vm-dir ~/workspace/hackathon-relate/qnx-env/vm
# -> FORGE PASS, exit 0, 10/10
```

The committed `project/` tree is the pristine (fixed) copy; the
defect exists only in `defect.patch` and in the broken run's
report.
