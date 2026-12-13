#!/bin/sh
# Forge guest test: upstream SQLite 3.50.0 (qnx-ports recipe
# configuration) on QNX 8.0, driven through its own sqlite3 shell.
#
# Every check compares the shell's actual output against an
# expected value. All expected values except the version banner
# and the compile-options list were reproduced beforehand with
# the host's independent sqlite3 (3.45.1, Ubuntu) running the
# identical SQL; the version banner is upstream's own 3.50.0 and
# the compile-options expectation is the qnx-ports recipe's
# define set, so both are fixed by the inputs, not by this run.
cd /data/sqlite-forge || exit 1
BIN=./sqlite3
TMP=./sqltmp
rm -rf $TMP wal-test.db wal-test.db-wal wal-test.db-shm
mkdir -p $TMP

pass() { echo "FORGE-RESULT: PASS $1"; }
fail() { echo "FORGE-RESULT: FAIL $1"; }

# chk <name> <sqlfile> <expected-single-line>
chk() {
  out=$($BIN :memory: < "$2" 2>/dev/null)
  if [ "$out" = "$3" ]; then pass "$1"; else fail "$1"; echo "  [$1] got: $out | want: $3"; fi
}
# chkgrep <name> <sqlfile> <pattern1> <pattern2>
chkgrep() {
  out=$($BIN :memory: < "$2" 2>&1)
  if echo "$out" | grep -q "$3" && echo "$out" | grep -q "$4"; then pass "$1"; else fail "$1"; echo "  [$1] got: $out"; fi
}

cat > $TMP/version.sql <<'SQL'
SELECT sqlite_version();
SQL
chk sqlite-version-banner $TMP/version.sql "3.50.0"

cat > $TMP/options.sql <<'SQL'
PRAGMA compile_options;
SQL
# The recipe's define set, read back from the binary itself.
# (The table-valued pragma_compile_options does not expose its
# column to a named SELECT, so this greps the PRAGMA output.)
out=$($BIN :memory: < $TMP/options.sql 2>/dev/null)
ok=1
for want in ENABLE_DBSTAT_VTAB ENABLE_FTS5 ENABLE_GEOPOLY ENABLE_RTREE "THREADSAFE=1" "MAX_VARIABLE_NUMBER=250000"; do
  echo "$out" | grep -qx "$want" || ok=0
done
if [ $ok -eq 1 ]; then pass recipe-compile-options; else fail recipe-compile-options; echo "  [recipe-compile-options] got: $out"; fi

cat > $TMP/ddl.sql <<'SQL'
CREATE TABLE t(a INTEGER PRIMARY KEY, b TEXT);
INSERT INTO t VALUES(1,'one'),(2,'two'),(3,'three');
SELECT (SELECT count(*) FROM t) || '|' || (SELECT sum(a) FROM t) || '|' || (SELECT b FROM t WHERE a=2);
SQL
chk ddl-dml-roundtrip $TMP/ddl.sql "3|6|two"

cat > $TMP/join.sql <<'SQL'
CREATE TABLE dept(id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE emp(id INTEGER PRIMARY KEY, dept INTEGER, sal REAL);
INSERT INTO dept VALUES(1,'eng'),(2,'ops');
INSERT INTO emp VALUES(1,1,100.0),(2,1,150.0),(3,2,80.0);
SELECT group_concat(name||'='||cnt||':'||tot, ';') FROM (SELECT d.name AS name, count(*) AS cnt, CAST(sum(e.sal) AS INTEGER) AS tot FROM emp e JOIN dept d ON d.id=e.dept GROUP BY d.name ORDER BY d.name);
SQL
chk join-aggregate $TMP/join.sql "eng=2:250;ops=1:80"

cat > $TMP/txn.sql <<'SQL'
CREATE TABLE t(x);
INSERT INTO t VALUES(1);
BEGIN; INSERT INTO t VALUES(2); COMMIT;
BEGIN; INSERT INTO t VALUES(3); ROLLBACK;
SELECT count(*) || '|' || sum(x) FROM t;
SQL
chk transaction-commit-rollback $TMP/txn.sql "2|3"

cat > $TMP/savepoint.sql <<'SQL'
CREATE TABLE t(x);
INSERT INTO t VALUES(10);
SAVEPOINT s;
INSERT INTO t VALUES(20);
SAVEPOINT s2;
INSERT INTO t VALUES(99);
ROLLBACK TO s2;
RELEASE s2; RELEASE s;
SELECT count(*) || '|' || sum(x) FROM t;
SQL
chk savepoint-partial-rollback $TMP/savepoint.sql "2|30"

cat > $TMP/plan.sql <<'SQL'
CREATE TABLE t(a TEXT, b INTEGER);
CREATE INDEX ita ON t(a);
INSERT INTO t VALUES('x',1),('y',2);
EXPLAIN QUERY PLAN SELECT b FROM t WHERE a='x';
SQL
chkgrep index-search-plan $TMP/plan.sql "SEARCH t USING INDEX ita" "SEARCH"

cat > $TMP/trigger.sql <<'SQL'
CREATE TABLE t(x);
CREATE TABLE audit(n INTEGER);
CREATE TRIGGER trg AFTER INSERT ON t BEGIN INSERT INTO audit VALUES(NEW.x*10); END;
INSERT INTO t VALUES(7);
SELECT n FROM audit;
SQL
chk trigger-fires $TMP/trigger.sql "70"

cat > $TMP/view.sql <<'SQL'
CREATE TABLE t(x);
INSERT INTO t VALUES(1),(2),(3),(4);
CREATE VIEW v AS SELECT x*2 AS y FROM t;
WITH c AS (SELECT sum(y) AS s FROM v) SELECT s FROM c;
SQL
chk view-over-cte $TMP/view.sql "20"

cat > $TMP/window.sql <<'SQL'
SELECT group_concat(rn||':'||v||':'||run, ';') FROM (SELECT row_number() OVER (ORDER BY x) AS rn, x AS v, sum(x) OVER (ORDER BY x) AS run FROM (SELECT 30 AS x UNION ALL SELECT 10 UNION ALL SELECT 20) ORDER BY rn);
SQL
chk window-functions $TMP/window.sql "1:10:10;2:20:30;3:30:60"

cat > $TMP/upsert.sql <<'SQL'
CREATE TABLE t(k TEXT PRIMARY KEY, v INTEGER);
INSERT INTO t VALUES('a',1);
INSERT INTO t VALUES('a',5) ON CONFLICT(k) DO UPDATE SET v=v+excluded.v;
SELECT v FROM t WHERE k='a';
SQL
chk upsert-on-conflict $TMP/upsert.sql "6"

cat > $TMP/fk.sql <<'SQL'
PRAGMA foreign_keys=ON;
CREATE TABLE p(id INTEGER PRIMARY KEY);
CREATE TABLE c(id INTEGER PRIMARY KEY, pid INTEGER REFERENCES p(id));
INSERT INTO p VALUES(1);
INSERT INTO c VALUES(10,2);
SELECT count(*) FROM c;
SQL
chkgrep foreign-key-enforced $TMP/fk.sql "FOREIGN KEY constraint failed" "^0$"

cat > $TMP/check.sql <<'SQL'
CREATE TABLE t(x CHECK(x>0));
INSERT INTO t VALUES(-1);
INSERT INTO t VALUES(5);
SELECT count(*) FROM t;
SQL
chkgrep check-constraint-enforced $TMP/check.sql "CHECK constraint failed" "^1$"

cat > $TMP/gencol.sql <<'SQL'
CREATE TABLE t(a INTEGER, b INTEGER GENERATED ALWAYS AS (a*3) STORED);
INSERT INTO t(a) VALUES(14);
SELECT b FROM t;
SQL
chk generated-column $TMP/gencol.sql "42"

cat > $TMP/json.sql <<'SQL'
SELECT json_extract('{"a":{"b":[10,20,30]}}', '$.a.b[1]') || '|' || json_array_length('[1,2,3,4]') || '|' || ('{"k":"v"}' ->> '$.k');
SQL
chk json-functions $TMP/json.sql "20|4|v"

cat > $TMP/fts5.sql <<'SQL'
CREATE VIRTUAL TABLE ft USING fts5(title, body);
INSERT INTO ft VALUES('qnx kernel notes','microkernel message passing'),('garden diary','tomatoes and rain');
SELECT title FROM ft WHERE ft MATCH 'microkernel';
SQL
chk fts5-match $TMP/fts5.sql "qnx kernel notes"

cat > $TMP/rtree.sql <<'SQL'
CREATE VIRTUAL TABLE rt USING rtree(id, x0, x1, y0, y1);
INSERT INTO rt VALUES(1, 0.0, 1.0, 0.0, 1.0), (2, 5.0, 6.0, 5.0, 6.0);
SELECT id FROM rt WHERE x0 >= 4.0 AND x1 <= 7.0 AND y0 >= 4.0 AND y1 <= 7.0;
SQL
chk rtree-range-query $TMP/rtree.sql "2"

cat > $TMP/strmath.sql <<'SQL'
SELECT upper('qnx') || '|' || replace('a-b-c','-','+') || '|' || substr('forge',2,3) || '|' || round(2.5) || '|' || abs(-7) || '|' || printf('%05d', 42);
SQL
chk string-math-functions $TMP/strmath.sql "QNX|a+b+c|org|3.0|7|00042"

cat > $TMP/dbstat.sql <<'SQL'
CREATE TABLE t(x); INSERT INTO t VALUES(1),(2);
SELECT count(*) FROM dbstat WHERE name='t';
SQL
chk dbstat-vtab $TMP/dbstat.sql "1"

cat > $TMP/soundex.sql <<'SQL'
SELECT soundex('forge');
SQL
chk soundex-function $TMP/soundex.sql "F620"

cat > $TMP/wal.sql <<'SQL'
PRAGMA journal_mode=WAL;
CREATE TABLE t(x);
INSERT INTO t VALUES(1);
SELECT count(*) FROM t;
SQL
out=$($BIN wal-test.db < $TMP/wal.sql 2>/dev/null)
exp=$(printf 'wal\n1')
if [ "$out" = "$exp" ]; then pass wal-journal-mode; else fail wal-journal-mode; echo "  [wal-journal-mode] got: $out"; fi

exit 0
