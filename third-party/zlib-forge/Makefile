# QNX Forge project wrapper for upstream zlib 1.3.1.
# Third-party code (Jean-loup Gailly / Mark Adler, zlib licence);
# the pristine tree lives in ../zlib (GitHub madler/zlib v1.3.1
# tarball, sha256 recorded in ../SHA256SUMS). The build stage
# compiles the library and its own test program (test/example.c)
# plus minigzip with the QNX SDP 8.0 toolchain.
CC = qcc -Vgcc_ntox86_64
CFLAGS = -O2 -I../zlib
Z = ../zlib
OBJS = build/obj/adler32.o build/obj/compress.o build/obj/crc32.o \
       build/obj/deflate.o build/obj/infback.o build/obj/inffast.o \
       build/obj/inflate.o build/obj/inftrees.o build/obj/trees.o \
       build/obj/uncompr.o build/obj/zutil.o build/obj/gzclose.o \
       build/obj/gzlib.o build/obj/gzread.o build/obj/gzwrite.o
all: build/example build/minigzip build/libz.a
build/obj/%.o: $(Z)/%.c
	@mkdir -p build/obj
	$(CC) $(CFLAGS) -c $< -o $@
build/libz.a: $(OBJS)
	@mkdir -p build
	$(CC) -A build/libz.a $(OBJS)
build/example: $(Z)/test/example.c build/libz.a
	$(CC) $(CFLAGS) -o $@ $(Z)/test/example.c build/libz.a
build/minigzip: $(Z)/test/minigzip.c build/libz.a
	$(CC) $(CFLAGS) -o $@ $(Z)/test/minigzip.c build/libz.a
clean:
	rm -rf build
