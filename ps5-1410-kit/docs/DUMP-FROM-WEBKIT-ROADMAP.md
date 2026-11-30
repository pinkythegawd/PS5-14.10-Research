# Executing the Kernel Dump from WebKit — 14.10 Roadmap

*The goal: run the kernel dump on your own 14.10 console through the WebKit
chain — no external tool, no other firmware. Status as of 2026-11-23.*

## What runs on 14.10 TODAY (verified, stable)

1. Host server (HTTP :80 + HTTPS :443 + DNS w/ PSN block) — 95%
2. STAGE 1: FontFace UAF heap leak — 100%
3. STAGE 2: Canvas alias → full bidirectional R/W on the face — 100%
4. STAGE 5: read oracle (`fonts.check`, u32 pairs, window [0, 0x10FFFF]),
   full-width FontFaceSet pointer (`face+0x58`), mixed-class slot bridge —
   all beacon-verified, crash-free across boots

This IS execution on WebKit at 14.10 — it just stops at the engine's memory.
Everything below is what turns "reads engine memory" into "reads kernel memory".

## The gap chain (each step gates the next)

```
WebKit R/W (HAVE)
  └─> code-pointer leak = WebProcess module base   ← THE BLOCKER
        └─> ROP chain / RIP control
              └─> syscalls from WebContent
                    └─> kernel R/W primitive
                          ├─> four-write (debug settings unlock)
                          └─> kernel dump (this tool)
```

* **Module base**: blocked at the oracle's mathematical limit — pointer low
  bytes exceed the codepoint window, and bmalloc's free-node destroys vtables
  of every freed chunk we can alias (see `docs/FACE-ANATOMY-14.10.md` §3).
  Every cheap angle tested and closed. Next ideas need a *live*-object alias
  (vtable intact) or a second, non-vtable-based leak bug.
* **ROP/RIP**: blocked on module base (fake vtable must point at real gadgets).
* **Kernel R/W**: blocked on ROP. The four-write recipe is written and staged
  (`zetaHEN/.../zetahen_kernel_flags.c`, verified-offsets-or-refuse) and the
  dump tool is written (`payload-elf/src/kernel_dump.c`) — both wait here.

## What is ready the moment kernel R/W lands

* **Dump tool**: `payload-elf/src/kernel_dump.c` — 4 KiB chunks, POSTs
  `/beacon/KDUMP-<n>` (≤32 KiB raw) or writes `/data/PS5_1410_kernel.bin`.
* **Receiver**: already live — `server.py` logs every `/beacon/...` POST body
  into `captures/`.
* **Reassembler**: `host/tools/kdump_reassemble.py` — turns the beacon log
  into the kernel `.bin` (reports missing chunk indices).
* **Analysis**: `tools/v1360-dumper/`, `docs/KERNEL_DUMP_ANALYSIS.md`.
* **Cross-FW diff**: `dumps/tools/kdiff.py` + `dumps/k1422_*` reference
  segments — drop in a 14.10 dump, get the offset map.

## Alternate route to the same dump (no WebKit escalation needed)

The KIMUNAKI tool that produced the 14.22 dump — running it on a 14.00/14.10
console produces our kernel image directly, skipping every box above. If a
friend/tester with a dump-capable setup has 14.00/14.10, that is the fastest
path to `FW_TABLE` verification; the WebKit route then reuses the same
verified offsets for the live four-write on consoles without that setup.

## Order of attack

1. Ask the Ziggy Discord for a KIMUNAKI (or equivalent) run on 14.00/14.10 —
   zero cost, immediate offsets.
2. In parallel: keep hunting a live-object alias / second leak bug for the
   module base (the only WebKit-side gap).
3. On kernel R/W (either route): dump → verify → set `verified=1` in
   `FW_TABLE` → four-write → STAGE 5 platform delivers zetaHEN.

*ZigZag — Ziggy PS5 Community & MikePinku (pinkythegawd).*
