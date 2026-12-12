#!/bin/sh
# Forge guest test: upstream zlib 1.3.1 self-tests on QNX 8.0.
# example.c has no final banner in 1.3.1: it exits non-zero on
# the first failed check and prints one line per test, so rc=0
# plus the late-stage test lines are the success signal.
cd /data/zlib-forge || exit 1
OUT=$(./example 2>&1)
rc=$?
echo "$OUT"
[ $rc -eq 0 ] && echo "$OUT" | grep -q "large_inflate(): OK" \
  && echo "$OUT" | grep -q "inflate with dictionary: hello, hello!" \
  && echo "FORGE-RESULT: PASS zlib-example-suite" || echo "FORGE-RESULT: FAIL zlib-example-suite"
echo "$OUT" | grep -q "zlib version 1.3.1" \
  && echo "FORGE-RESULT: PASS zlib-version-banner" || echo "FORGE-RESULT: FAIL zlib-version-banner"
RT=$(printf 'qnx-forge-zlib-roundtrip-0123456789' | ./minigzip | ./minigzip -d)
[ "$RT" = "qnx-forge-zlib-roundtrip-0123456789" ] \
  && echo "FORGE-RESULT: PASS minigzip-roundtrip" || echo "FORGE-RESULT: FAIL minigzip-roundtrip"
exit 0
