# QNX Forge project wrapper for upstream SQLite 3.50.0.
# Third-party code (SQLite, public domain); the pristine
# amalgamation lives in ../sqlite (official sqlite.org
# sqlite-amalgamation-3500000.zip, sha256 in ../SHA256SUMS).
#
# The compile-time configuration is taken verbatim from the
# official QNX port recipe (qnx-ports/build-files, ports/sqlite,
# common.mk): the same _amalgamation define set and the same
# feature switches its configure invocation uses (threadsafe,
# FTS3/FTS4/FTS5, session). SQLITE_ENABLE_PREUPDATE_HOOK is added
# because upstream's configure enables it automatically with
# --enable-session (the session code is guarded by it). The recipe itself builds through the
# QNX recurse.mk system and installs into the SDP target tree;
# this wrapper compiles the identical version with the identical
# defines into Forge's build/ contract instead.
CC = qcc -Vgcc_ntox86_64
DEFINES = -DSQLITE_ENABLE_FTS3_PARENTHESIS \
          -DSQLITE_ENABLE_COLUMN_METADATA \
          -DSQLITE_SECURE_DELETE \
          -DSQLITE_ENABLE_UNLOCK_NOTIFY \
          -DSQLITE_ENABLE_RTREE \
          -DSQLITE_ENABLE_GEOPOLY \
          -DSQLITE_USE_URI \
          -DSQLITE_ENABLE_DBSTAT_VTAB \
          -DSQLITE_SOUNDEX \
          -DSQLITE_MAX_VARIABLE_NUMBER=250000 \
          -DSQLITE_THREADSAFE=1 \
          -DSQLITE_ENABLE_FTS3 \
          -DSQLITE_ENABLE_FTS4 \
          -DSQLITE_ENABLE_FTS5 \
          -DSQLITE_ENABLE_SESSION \
          -DSQLITE_ENABLE_PREUPDATE_HOOK \
          -DSQLITE_ENABLE_MATH_FUNCTIONS
CFLAGS = -O2 -I../sqlite $(DEFINES)
S = ../sqlite
all: build/sqlite3 build/libsqlite3.a
build/obj/sqlite3.o: $(S)/sqlite3.c $(S)/sqlite3.h
	@mkdir -p build/obj
	$(CC) $(CFLAGS) -c $(S)/sqlite3.c -o $@
build/libsqlite3.a: build/obj/sqlite3.o
	@mkdir -p build
	$(CC) -A build/libsqlite3.a build/obj/sqlite3.o
build/sqlite3: $(S)/shell.c build/libsqlite3.a
	$(CC) $(CFLAGS) -o $@ $(S)/shell.c build/libsqlite3.a -lm
clean:
	rm -rf build
