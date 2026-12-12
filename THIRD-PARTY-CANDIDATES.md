# QNX Forge - third-party project candidates (inventory, 2026-12-12)

Purpose: grow Forge's verification targets beyond the author's own
project family (qnx-watchdog / qnx-pulseguard / qnx-bms / qnx-forge).
This file inventories the third-party source trees that **already
exist locally** - no downloads were made for this inventory.

Search scope and method (2026-12-12):
- `~/workspace` - directory-name scan (depth 4) for ~40 well-known
  library names (sqlite, zlib, curl, openssl, lua, mbedtls, sodium,
  cjson, protobuf, sdl, expat, ...) plus a distinctive-file scan
  (depth 6: `sqlite3.c`, `cJSON.c`, `mongoose.c`, `miniz.c`,
  `stb_image.h`, `lz4.c`, `xxhash.h`, ...). No hits outside the
  entries below.
- `~/qnx800` (QNX SDP 8.0 install) - directory listing of `target/`
  and `host/`; contains headers and prebuilt libraries only, no
  third-party source trees.
- Anything marked 推測 / "speculation" below is an estimate, not a
  measured result.

## Verified already

### 1. libzmq (ZeroMQ) 4.3.5 — ✅ 検証済み (VERIFIED)
- Path: `/home/hatch/workspace/hackathon-relate/qnx-zeromq/src/libzmq`
  (Forge wrapper: `.../qnx-zeromq/forge-project`)
- Upstream: ZeroMQ / libzmq 4.3.5 (zeromq.org, LGPL/MPL-family licence;
  see the tree's LICENSE file).
- Test method: upstream's own test programs (`tests/` in the tree).
  Forge runs a staged subset of 12 binaries (inproc / tcp / ipc
  transports + core behaviour); the suite's own guest runner had
  already passed 27/27 before the Forge subset was chosen.
- QNX build prospects: **proven** - Forge end-to-end PASS 12/12 on
  the QNX 8.0 QEMU guest, plus a correct FAIL on the deliberately
  corrupted negative-control twin (see RESULTS.md, 2026-12-11).

## Present locally, not yet Forge-verified

### 2. BearSSL v0.6-39-g7bea48e — port already proven by hand; Forge run pending
- Paths (several copies of the same upstream):
  - `/home/hatch/workspace/hackathon-relate/qnx-bearssl/upstream/BearSSL`
    (pristine upstream clone, pinned revision `7bea48e`)
  - `/home/hatch/workspace/hackathon-relate/qnx-bearssl/build-qnx`
    (x86_64 QNX build tree, binaries in `build/`) and
    `.../qnx-bearssl/build-aarch64` (aarch64le build tree)
  - `/home/hatch/workspace/hackathon-relate/bearssl-qnx` - packaging
    repo only (conf/QNX.mk, demo, logs; its `build-qnx.sh` clones
    upstream on demand - not itself a source tree)
  - `/home/hatch/workspace/hackathon-relate/qnx-ports-pr/ports/BearSSL`
    (qnx-ports recipe: Makefile + conf/)
- Upstream: BearSSL by Thomas Pornin (bearssl.org, MIT).
- Test method: upstream's own suites - `build/testcrypto all`
  (99 suites), `build/testx509` (53 cases, needs `test/x509/`
  fixtures staged next to the working directory), and a `brssl`
  mutual-TLS demo (client cert enforced). All three were run by
  hand on the QNX guest on 2026-12-10 with logs in
  `qnx-bearssl/logs/` (all PASS, matching the host baseline).
- QNX build prospects: **proven by hand** (the whole port is one
  file, `conf/QNX.mk`). A Forge wrapper (`qnx-bearssl/Makefile`)
  and `qnx-bearssl/guest-test.sh` were added on 2026-12-12; the
  Forge end-to-end run itself is still pending (guest runs are
  serialized by the parent agent).

## Found but NOT candidates

### 3. SDP-bundled third-party libraries — prebuilt only, no sources
- Path: `/home/hatch/qnx800/target/qnx/x86_64/usr/lib/` (and the
  `aarch64le` twin), headers under `.../target/qnx/usr/include/`.
- Contents include prebuilt `libcurl` (.a/.so), `libexpat`
  (.a/.so), OpenSSL `libcrypto.so.3`, `libfscrypto`, etc., shipped
  as part of QNX SDP 8.0.
- Why not a candidate: there is no source tree to build - Forge's
  build stage has nothing to compile. At most these could be
  link-and-run smoke targets for a hand-written test program,
  which would test our program, not a third-party build.
  (推測: a "links against SDP libcurl and fetches a page in the
  guest" check is feasible, but it verifies the SDP, not a port.)

### 4. Python virtualenvs — not QNX C targets
- `/home/hatch/workspace/hackathon-relate/.venv`,
  `/home/hatch/workspace/kaggle-gpu/.venv` - CPython 3.12 trees for
  host-side tooling. Not third-party C libraries and not built for
  QNX; excluded.

### 5. Audit clones of rivals' entries — excluded by purpose
- `/home/hatch/workspace/hackathon-relate/audit-clone-2026-12-11/repo`,
  `/home/hatch/workspace/hackathon-relate/audit-rivals-2026-12-11/repo`
  - clones of other hackathon entries kept for audit comparison.
  They are neither third-party libraries nor ours to verify with
  Forge; excluded (and not to be built or run from this inventory).

### 6. Archives that are not source trees
- `~/workspace/browser_downloads/...` (Google Takeout zips),
  `~/workspace/backups/*.zip` (note backups),
  `~/workspace/hackathon-relate/qnx-env/bearssl-*.tar.gz`
  (packaging snapshots of entry 2 above). No additional upstream
  source trees found in archive form.

## Absent locally (would need a download - not inventoried as present)

The name/file scans found **no** local copies of the usual small,
portable Forge-sized candidates - e.g. SQLite, zlib, cJSON, Lua,
duktape, libsodium, lz4, expat (source), libpng. If Forge's target
list should grow beyond libzmq + BearSSL, one of these would have
to be fetched first. (推測: single-file or few-file libraries with
self-contained test suites - SQLite's `test` tree is large; cJSON
and lz4 ship small test programs - are the most promising shape
for the Forge contract: a `guest-test.sh` that runs upstream tests
and prints FORGE-RESULT lines. None of this has been tried; treat
as speculation until a tree is actually downloaded and built.)
