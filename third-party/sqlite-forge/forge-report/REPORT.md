# QNX Forge report - sqlite-forge
Verdict: **PASS** (all stages passed)
Started: 2026-12-13T11:56:25+0000

## build: OK
- build/libsqlite3.a (2115202 B) sha256 `b83faefd1b6abe9b...`
- build/sqlite3 (2031256 B) sha256 `7a248ee833d09dd1...`

## boot: OK

## deploy: OK

## test: OK
- PASS: sqlite-version-banner
- PASS: recipe-compile-options
- PASS: ddl-dml-roundtrip
- PASS: join-aggregate
- PASS: transaction-commit-rollback
- PASS: savepoint-partial-rollback
- PASS: index-search-plan
- PASS: trigger-fires
- PASS: view-over-cte
- PASS: window-functions
- PASS: upsert-on-conflict
- PASS: foreign-key-enforced
- PASS: check-constraint-enforced
- PASS: generated-column
- PASS: json-functions
- PASS: fts5-match
- PASS: rtree-range-query
- PASS: string-math-functions
- PASS: dbstat-vtab
- PASS: soundex-function
- PASS: wal-journal-mode
