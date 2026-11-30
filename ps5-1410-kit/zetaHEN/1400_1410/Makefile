# etaHEN-14.10 build (ps5-payload-sdk, same as ../payload-elf).
CC      ?= ps5-payload-clang
CFLAGS  := -O2 -ffreestanding -fno-stack-protector -nostdlib
LD      ?= ps5-payload-ld
LDFLAGS := -nostdlib -Wl,-T,../payload-elf/payload.ld

OBJS := src/main.o src/kernel_flags.o src/shellui_toolbox.o

etahen1410.elf: $(OBJS)
	$(LD) $(LDFLAGS) -o $@ $(OBJS) -lc

src/%.o: src/%.c
	$(CC) $(CFLAGS) -c -o $@ $<

clean:
	rm -f $(OBJS) etahen1410.elf

.PHONY: clean
