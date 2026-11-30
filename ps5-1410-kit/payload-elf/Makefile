# ps5-payload-sdk build for the 14.10 debug-settings payload.
# Requires the ps5-payload-dev/sdk toolchain (clang targeting x86_64-scei-ps5-elf).
#
#   make          -> payload.elf
#   make clean

CC      ?= ps5-payload-clang
CFLAGS  := -O2 -ffreestanding -fno-stack-protector -nostdlib
LD      ?= ps5-payload-ld
LDFLAGS := -nostdlib -Wl,-T,payload.ld

OBJS := src/payload.o src/debug_settings.o src/kernel_dump.o

payload.elf: $(OBJS) payload.ld
	$(LD) $(LDFLAGS) -o $@ $(OBJS) -lc

src/%.o: src/%.c
	$(CC) $(CFLAGS) -c -o $@ $<

clean:
	rm -f $(OBJS) payload.elf

.PHONY: clean
