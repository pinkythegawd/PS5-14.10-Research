# 14.22 Kernel Dump + SDK Offset Verification — 2026-11-24 session

## [FILL IN] answers — the 14.22 dump in hand

* **SHA-256** (segment files in `dumps/`):
  * text  `d7a48e4b0f48804884a285472b83de6162ca233e408c2ec301067f14cb203d51` (13,500,416 B = 0xCE0000)
  * rodata `c2ef5e8d07e7b3d6f7043e27c11ed73f6743b5eba833ff49be0ec3b93dbbd65c` (14,307,328 B = 0xDA5000)
  * data  `67f10a1cafc91f169a055824e7dca1f3ff0a13bc8ea5c765fad27d7be7bb2abe` (filesz 19,778,600 B = 0x12DCC28, memsz 0x23DD040)
  * hv    `5859f312c1dbb99bfd9b691c7175598844e8d7ab6a056fc846370fb63c57f786` (471,040 B)
* **Text present**: YES — real plaintext x86-64; entry `0xffffffff8045a6c0` →
  `mov word [0x472], 0x1234` (FreeBSD boot-flag store). Capture method
  (KIMUNAKI): **unknown** — tool internals not documented in the artifacts.
* **Rebuilt/static load addresses** (ELF phdr): text `0xffffffff80210000`,
  rodata `0xffffffff80ef0000`, data `0xffffffff81c95000`.
  These are NOT runtime addresses (runtime 14.10 image =
  `0xFFFFFFFF91800000`–`0xFFFFFFFF979FF000`, 98 MB, per
  `docs/FAULT_CODE_ORACLE_14_10.md`).
* Build string: data+`0x2f388` = `r230580/releases/14.22 Oct 27 2026 02:17:44`.
* **Data segment is truncated relative to runtime**: 13.60 live flat dump
  (`dumps/k1360-flat.bin`, `reference/kernel-13.60-live.json`) shows the
  runtime data region = 90,177,536 B; our 14.22 data file = 19.7 MB (memsz
  37.6 MB). SDK data-relative offsets up to `0x315B510` (51.7 MB) are
  therefore **unverifiable in this image**.

## SDK v0.50 offset-table verification (`reference/sdk-0.50-crt-kernel.c`)

The full per-FW table lives in `ps5-payload-dev/sdk v0.50 crt/kernel.c`
(shipped with our toolchain, `build-zetahen.ps1:17-19` pins it).

* **13.60 row VERIFIED against the live 13.60 dump**:
  * `SECURITY_FLAGS = DATA_BASE + 0xD9C064` → flags `0x17`,
    target_id `0x82` @+9, qa `0x10300` @+0x24, utoken `0x1` @+0x8C ✓
  * `ALLPROC = DATA_BASE + 0x28C9E80` → `0xffff8e777997d9e0` (kernel heap) ✓
  * `ROOTVNODE = DATA_BASE + 0x314B510` → `0xffff8e77033bcf00` (same arena) ✓
* **14.x block** (`case 0x14000000/14100000/14200000/14220000`, one shared):
  * `TEXT_BASE = DATA_BASE - 0x0CE0000` (contiguous; 0xCE0000 = text size)
  * `ALLPROC   = DATA_BASE + 0x28D9EA0`
  * `SECURITY_FLAGS = DATA_BASE + 0x0DA4064`  ← our four-write row
  * `ROOTVNODE = DATA_BASE + 0x315B510`
  * `BUS_DATA_DEVICES = DATA_BASE + 0x20A8878`
  * `TARGETID = SECURITY_FLAGS + 0x09`, `QA_FLAGS = +0x24`, `UTOKEN = +0x8C`
  (matches `zetaHEN/.../zetahen_kernel_flags.c:59-62` write offsets exactly)
* 14.x row device-unverified (no 14.00–14.22 dump covers the region);
  provenance = upstream (Gezine PR #78 merged for 14.20/14.22, 14.00/14.10
  rows pre-existing).

## 14.22 dump cross-check: NEGATIVE

* `SECURITY_FLAGS @+0xDA4064` in the captured data = all zeros.
* Signature scan with the verified 13.60 profile (flags ≤ 0xFF,
  tid ∈ {0x82,0x83} @+9, qa ≤ 0x100000, utok ≤ 1): 1331 candidates, all noise
  (0x82 bytes inside kernel-VA pointer runs).

## Runtime layout (follow-up session, 2026-11-24)

* 13.60 live flat dump content profile: text-section TAIL = rel.ro content
  (1610 strings/MB + pointer tables), data-head = pointer-heavy. The flat
  "text" = the whole RX span (text + rel.ro merged), and
  `data_base = RX_start + RX_span_size` (13.60: 0xCC0000 = SDK gap exactly).
  → **At runtime, the data region follows the ENTIRE RX span; rodata is not
  mapped as a separate span between text and data.**
* KIMUNAKI 14.22 ELF = synthesized rebuild (p_vaddr also in the p_paddr
  slot, p_align 2MB); its [text][rodata][data] static adjacency is NOT
  runtime adjacency.
* 14.22 SDK block verification: FAILED under every reading —
  security_flags = zeros at +0xDA4064 in BOTH the data span and the
  rodata span; ALLPROC (+0x28D9EA0) exceeds the data span memsz (0x23DD040)
  entirely when anchored at the data base. → The 14.20/14.22 grouping in
  the SDK block is not supported by this dump; consistent with 14.20's AIO
  rework having moved data-segment layout. The 14.00/14.10 rows stand on
  pre-14.20 provenance only.
* 14.22 rel.ro span profile: 8.5% kernel-VA function pointers, no strings
  (genuine .data.rel.ro). Data span: 60% zeros, 300 strings/2MB (genuine
  .data). Segments are correctly labeled as content — the question is only
  their runtime adjacency.
* FINAL runtime model (string-filter correction supersedes both earlier
  readings): the 14.22 "text" span = PURE CODE (the earlier "strings" were
  x86-64 prologue bytes: `AWAVAUATSH`, `[A\A]A^A_]`). Real-string profile:
  text = in-code banners only; rel.ro = `A Chassis`/`HiFi2…` + pointer
  tables; data = build string + ajm strings.
  DECISIVE: the 13.60 flat dump's DATA-head contains the rel.ro content
  (`A Chassis`, `Montgomery with scatter/gather`) ⇒ at runtime rel.ro sits
  INLINE between text and data, and the SDK's DATA_BASE = the rel.ro span
  start (= text end), NOT the .data start.
* Runtime layout 14.x: [text/code RX 0xCE0000][rel.ro RW-at-runtime
  0xDA5000][.data filesz 0x12DCC28 + bss → memsz 0x23DD040]. The SDK's
  TEXT_BASE = DATA_BASE − 0xCE0000 = text size ✓; .data true start =
  DATA_BASE + 0xDA5000. rel.ro must be writable at runtime (the four-write
  recipe writes inside that region) ⇒ PS5 kernel does not enforce RELRO.
* Slide/gadget math: linear-image-mapping model — the loader maps the
  kernel ELF from file 0, headers included, at/under a base; image_start
  (oracle) = the mapped header region 64KB below the text.
  runtime(gadget) = image_start + 0x10000 + (static_VA − 0xffffffff80210000).
  Content-read expectations at image_start: \x7fELF (headers mapped there
  — jackpot: real phdrs + slide in one read); at image_start+0x10000:
  `e8` (matches both FWs' text files, same logical text start).
* ALLPROC DATA_BASE+0x28D9EA0: INSIDE the runtime data region
  (rel.ro 0xDA5000 + data memsz 0x23DD040 = 0x31E2040 > 0x28D9EA0);
  lands in .bss (0x1B34EA0 past .data start, filesz 0x12DCC28) ⇒ mapped,
  content unverifiable from the dump file (bss), expect a heap pointer.
  Earlier "past memsz" claim was anchored at the .data span only — wrong
  under the corrected DATA_BASE definition.
* Q4 (RELRO): the kernel ELF has NO PT_GNU_RELRO segment (phdrs = PHDR,
  3×LOAD, DYNAMIC only). The rel.ro LOAD's phdr flags = 4 (R-only), but
  writability at runtime is supported by: (a) the SDK offset rows come
  from working payloads on real consoles that WRITE there; (b) the 13.60
  flat capture's probe-based RW classification placed the rel.ro content
  in the writable data section. Conclusion: writable; a wrong-offset write
  into a genuinely-RO page would kernel-panic (not a graceful error), so
  verify by READ first.
* 14.22 rel.ro tail = ALL ZEROS in the captured file
  (0xDA3C00..0xDA5000 nonzero=0) — flags struct absent on 14.22, matching
  the 14.20-rework story. Zero-tail cannot be distinguished from padding
  statically.
* Verified 13.60 flags-struct byte texture (data_region+0xD9C064) — use
  as the shape to expect on 14.10:
  `17 00 00 00 | 00*4 | 01 02 82 00 1a 28 00 00 | 00*12 |
   c3fbfdef b5b695a5 3846fb9f 24e5e94e (16B per-console high-entropy)
   | 00 03 01 00 | 00*…`
  tid=0x82 @+9, qa=0x10300 @+0x24, utok=0x1 @+0x8C; neighborhood nonzero
  (`ffffffffffffffff`, `SSLP`-bytes right before). Surrounding-all-zeros
  = wrong location.
* 13.60 region map: rel.ro-style pointer-dense head 0x0..0x1E0000,
  then .data; version string `releases/13.60` at data_region+0xDC3F48,
  i.e. the 13.60 flags sat ~163KB before the version string.

## New artifacts

* `dumps/k1360-flat.bin` (99 MiB) — public 13.60 live reconstruction,
  text @ `0xffffffff9e3f0000` (13,369,344 B), data @ `0xffffffff9f0b0000`
  (90,177,536 B), 688 zero-filled unmapped pages.
* `dumps/reference/` — SDK v0.50 crt/kernel.c, Relapse 13.60 offsets
  (`kaslr: { mode: "rtmsg2", retStatic: 0x00AE2DA0, retLow16: 0x2DA0 }`),
  13.60 dump metadata.
* `dumps/tools/kdiff.py` (string-anchor cross-FW diff, self-test pass),
  `dumps/tools/scan_secflags.py`.

## Walk direction + evidence caveats (final)

* Oracle hit derivation (from docs/FAULT_CODE_ORACLE_14_10.md): 1001a =
  ascending 2MB scan (512 candidates from 0xFFFFFFFF80000000); 1002a then
  refined BOTH edges at 4KB (3584 probes) — "the first present page is
  0xFFFFFFFF91800000". The reported base = the region's low edge at 4KB
  precision, NOT a chance grid landing ⇒ NO walk needed; base = 0x91800000
  directly. This kills the "headers unmapped, text at +0x10000" model
  (that would put the first present page at 0x91810000). Two live models:
  (a) headers mapped at the 2MB-aligned base → read at base = \x7fELF,
  text = base+0x10000; (b) loader realigns text onto the boundary →
  read at base = `e8`, text = base. Gadget formula differs by 0x10000.
  Both measured 14.10 boots (A 0x91800000, B 0xD8000000) = 2MB-aligned.
* Entry signature (FW-stable base locator): `66 c7 04 25 72 04 00 00
  34 12` (mov word [0x472], 0x1234 — FreeBSD boot-flag store, values not
  Sony-specific). Occurs EXACTLY ONCE in 13.5MB of 14.22 text, at
  text+0x24A6C0, followed by `6a 02 9d` (push 2; popf). With read access:
  scan the image for it → entry_runtime; distance from base = 0x25A6C0
  (headers model, validates the 14.10 static layout) vs 0x24A6C0 (realign
  model). Assumes 14.10 entry offset = 14.22's (same-family assumption).
* OPEN ITEM: mapped image = 98MB (0x6200000) vs static span ≈ 62MB
  (0x3E62040 incl. bss) — extra ~36MB mapped at runtime (segment alignment
  gaps and/or adjacent kernel mappings). Does not affect base/write
  questions; the reads will map the true layout.
* Write-target dependency: DATA_BASE = text_base + 0xCE0000 ⇒ the 64KB
  base question moves the four-write target too, and the post-write
  read-back cannot catch a base error (it re-reads the same wrong
  address). The PRE-write neighborhood read (0x100 bytes at
  DATA_BASE+0x0DA3E0) is the real gate: a 64KB-off base fails the
  texture match ⇒ no write.
* CAVEAT: the 14.22 dump's rel.ro zero-tail could be a rebuild artifact
  (KIMUNAKI's synthesized ELF may zero-fill uncaptured pages, like the
  13.60 flat dump's documented zero-filling). "14.20 moved the struct" is
  suggestive, not proven — a live 14.2x read at DATA_BASE+0x0DA4064 showing
  a real struct would mean the tail is filler and the SDK block may hold
  for 14.2x. The live read is the arbiter either way.
* Slide constant: static image base = 0xffffffff80200000 (headers),
  text = 0xffffffff80210000 — from the 14.22 phdrs; assumed for 14.10
  under the upstream one-family claim. The phdr read at the hit makes the
  constant self-correcting (slide = runtime_base − static_base from the
  device's own headers).
