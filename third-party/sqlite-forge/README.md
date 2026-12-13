# sqlite-forge — Forge verification of SQLite 3.50.0

## Why this target

Forge's verified set before this run: zlib 1.3.1, BearSSL, the
author's own projects (WatchdogMgr / PulseGuard / CellGuard) and a
libzmq subset. The gap an independent audit named was breadth: one
more large, real, third-party codebase.

SQLite was the first-choice candidate:

- It is one of the most widely deployed codebases in existence,
  and the official QNX port recipe already exists in
  qnx-ports/build-files (`ports/sqlite`), pinned to version
  3.50.0 — so the version and the compile-time configuration
  could be taken from the port the QNX ecosystem itself ships,
  not invented here.
- The recipe's own test evidence is thin by design: its
  `test.result` records only fuzz runs (fuzzcheck: 46,391 tests,
  0 errors; sessionfuzz: 339 cases, 0 crashes). No deterministic
  functional test of the ported build is published with the
  recipe. That is exactly the hole a Forge run fills.

## What was built

The official amalgamation (sqlite.org,
`sqlite-amalgamation-3500000.zip`, sha256 recorded in
`../SHA256SUMS`) compiled with the QNX SDP 8.0 toolchain,
using the recipe's define set verbatim from
`ports/sqlite/common.mk` (FTS3 parenthesis, column metadata,
secure delete, unlock notify, RTREE, GEOPOLY, URI, DBSTAT,
SOUNDEX, max variable number 250000; threadsafe; FTS3/FTS4/FTS5;
session — plus `SQLITE_ENABLE_PREUPDATE_HOOK`, which upstream's
configure turns on automatically with `--enable-session` and
without which the session code does not compile).

Artifacts: `build/sqlite3` (the upstream shell) and
`build/libsqlite3.a`.

## Test scope — how the subset was cut

Upstream's full test suite (~300 Tcl test files, hundreds of
thousands of cases) runs on `testfixture`, which needs a Tcl
build for the target; there is no Tcl in the QNX guest, and
porting Tcl was out of scope for this run. The official recipe
does not run the Tcl suite either (fuzz only, above).

So the Forge subset is a deterministic SQL battery of 21 named
checks executed through the upstream `sqlite3` shell in the
guest, covering: version banner; the recipe's compile options
(read back with `PRAGMA compile_options`); DDL/DML roundtrip;
JOIN + aggregation; COMMIT/ROLLBACK; savepoint partial rollback;
index use in the query plan; triggers; views over CTEs; window
functions; UPSERT; foreign-key and CHECK constraint enforcement
(error text and surviving row count); generated columns; JSON
functions; FTS5 matching; RTREE range query; string/math
functions; the DBSTAT virtual table; SOUNDEX; and WAL journal
mode on a file database.

Every expected value except the version banner and the
compile-options list was first reproduced with the host's
independent sqlite3 (3.45.1, Ubuntu) running the identical SQL,
so the guest is compared against an independent implementation
of the same semantics, not against its own output. The two
exceptions are fixed by the inputs: the banner is upstream's
version string, and the compile-options expectation is the
recipe's define set.

Not covered, deliberately: the Tcl suite (above), fuzzcheck
(needs the fuzz corpus databases from the source tree; the
recipe's published fuzz result stands as its evidence), the
session extension's runtime behaviour (compiled in per the
recipe; not exercised), and performance measurement.
