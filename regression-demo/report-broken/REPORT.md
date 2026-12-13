# QNX Forge report - qnx-watchdog
Verdict: **FAIL** (see stages)
Started: 2026-12-13T09:12:16+0000

## build: OK
- build/wdog (14688 B) sha256 `7c2245f73beda601...`
- build/wdog-chaos (13952 B) sha256 `21351371aff61fe6...`
- build/wdog-client (13800 B) sha256 `f39d30f4489e05ab...`
- build/wdog-swarm (13760 B) sha256 `31d74fd2b1dca8e6...`

## boot: OK

## deploy: OK

## test: FAILED
- FAIL: healthy-feeds
- FAIL: hang-miss-detected
- PASS: status-table
- FAIL: swarm-peak-64-clients
- FAIL: swarm-hang-misses-exact
- FAIL: swarm-all-departed-accounted
- PASS: chaos-no-missed-detections
- FAIL: chaos-no-false-detections
- FAIL: chaos-no-duplicate-misses
- FAIL: chaos-accounting-match
