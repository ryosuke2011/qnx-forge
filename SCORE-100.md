# QNX Forge (qnx-forge) — SCORE-100 Checklist
- Category: Developer Tooling & Host Tools
- Audit v2: **73 = Tech 20 / Design 15 / Impact 20 / Innovation 18**
- Rule: numbers only from README.md / RESULTS.md / qnxforge.py folder reports + ../qnx-zeromq/forge-project*/forge-report/report.json.

## 1. Technological Implementation (25) — audit 20
### Evidence needed
- End-to-end runs on multiple projects with committed report.json (hashes, timings, per-test results, transcript), plus a negative control that must FAIL with nonzero exit.
### Present
- RESULTS.md table 1: qnx-watchdog PASS exit 0; qnx-pulseguard PASS exit 0; demo-broken FAIL exit 1 (sanity PASS, intentional-failure FAIL — caught). `demo-broken/forge-report/report.json` in folder.
- Brush-up table 2: upstream libzmq 4.3.5 suite PASS **12/12**; broken twin FAIL exit 1 naming `test_stream_broken`; PulseGuard re-run PASS 6 checks. Reports at `../qnx-zeromq/forge-project/forge-report/report.json` and `../qnx-zeromq/forge-project-broken/forge-report/report.json`.
- Contract in README.md / DESIGN.md: exit 0 only if build succeeds, ≥1 result line exists, and every result is PASS. Reports carry SHA-256 + size per artifact and stage timings.
- Own bugs caught and fixed, documented in RESULTS.md (prompt newline, marker echo race, chunked deploy of 6 files after ~1,100-char line garbling).
### Missing / deductions
- Orchestrator scale is small (audit: 187-line orchestrator — evaluation unchanged); no CI integration (SARIF/GitHub Actions), no MCP/agent interface, no parallel or multi-guest runs evidenced.
- King gap (audit context): new Pulse Studio offers browser-touchable cockpit + MCP bridge + closed-loop SLA gate — Forge has none of these surfaces yet.
- [ ] Add CI mode evidence (a real CI run log) or an agent/CLI gate demo using exit codes already implemented.

## 2. Design (25) — audit 15
### Evidence needed
- Live Devpost page, published video, and a judge-touchable report viewer — the report is the product, so it must be browsable without cloning.
### Present
- REPORT.md + report.json per run are human/machine readable; NEW `dashboard/index.html` (sortable project/verdict table, libzmq + broken-twin report tabs + replay).
### Missing
- **Not submitted** (audit: video reportedly produced but unpublished) — effective score 0 until submitted.
- No hosted report viewer linked from a live page yet. [ ] Publish page + link dashboard as the report viewer.

## 3. Potential Impact (25) — audit 20
### Evidence needed
- Verification of code Forge did not grow up with, and ideally an external user running it on their own project.
### Present
- Audit-recognised step: **third-party code verified** — upstream libzmq tests (someone else's code and tests) passed 12/12, and the corrupted-ELF twin was correctly failed. This moved Impact 19→20.
- Reused across the portfolio: reports exist for watchdog, pulseguard, bms (each project's forge-report/).
### Missing / deductions (audit, honest line)
- libzmq was brought in **for the author's own ZeroMQ project** — it is not external-user adoption. Adoption by a genuinely external user remains **zero**.
- [ ] Get one external project run (or a public user following README.md end-to-end) and commit that report.

## 4. Innovation & AI Creativity (25) — audit 18
### Evidence needed
- Show the idea judges haven't seen: a pipeline that cannot rubber-stamp, proven by negative controls at two levels (toy demo + corrupted real binary).
### Present
- Thesis in DESIGN.md: "a pipeline that cannot fail is a rubber stamp" — enforced by contract (no result lines = fail) and by two negative controls in RESULTS.md.
- Hash-pinned reports: hashes prove *what* ran, transcript proves *what happened* (DESIGN.md).
- Chunked-deploy fix derived from a real guest-shell failure is a QNX-specific tooling insight, documented with the failure signature (BEL/backspace noise, truncated `test_pair_in`).
### Missing
- No AI/agent-facing innovation yet (king's MCP closed loop is the audit's contrast); Forge's AI-creativity story is currently the verification design, not an AI feature. [ ] Either add an agent-consumable gate (structured verdict for CI/AI) and demo it, or present the category honestly on tooling rigour.

## Brush-up wave 2026-12-12 — status
- **RESOLVED (third-party thinness)**: verified projects grew from libzmq alone to libzmq (12/12, re-verified on the wave-3 library) + BearSSL 0.6 (4/4) + zlib 1.3.1 (3/3, pristine tarball, SHA-256 recorded, compiled by Forge's build stage). Negative controls re-verified (both caught).
- **ADDED**: report.html output for every run (self-contained, judge-browsable) + --html-only regeneration.
- **RE-VERIFIED**: whole portfolio in this wave — PulseGuard 9/9, CellGuard 14/14, WatchdogMgr 10/10, BearSSL 4/4, libzmq 12/12, zlib 3/3, all PASS.
- **REMAINING**: external adoption still zero (the verified third parties are libraries, not users of Forge); orchestrator is still a single-host tool (no CI/MCP integration); not yet submitted.
