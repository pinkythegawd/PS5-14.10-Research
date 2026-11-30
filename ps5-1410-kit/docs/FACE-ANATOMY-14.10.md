# Face Anatomy & Alias Mechanics — PS5 14.10 / WebKit 605.1.15

*Beacon-verified on console, sessions of 2026-11-23. Probe: `probes/p5-oracle-test.html`
(STAGE 5). All addresses are per-boot; never reuse across WebProcess restarts.*

## 1. The alias

The Stage-1 FontFace UAF (p563) frees a `CSSFontFace` C++ object; the spray's
192-byte (0xC0) `ArrayBuffer` reclaims its chunk. One leaked buffer (`bufs[0]`)
is therefore the face's memory, JS-readable and JS-writable:

* JS writes to `bufs[0]+0x20` become the face's `m_ranges` data pointer
  (the **aim**); `+0x28` = range count, `+0x2C` = capacity.
* The `fonts.check` oracle reads the range pair `(u32@aim, u32@aim+4)` as
  `from`/`to` → coverage window → a controlled arbitrary-read of u32 pairs.
* **The oracle window is the Unicode codepoint space `[0, 0x10FFFF]`.**
  Pointer low bytes are *mathematically* unreachable: any u32 containing a
  pointer's bytes 0–2 also contains byte 3 (`0x00`) or byte 4 (`0x10`) of the
  qword, landing ≥ 0x10000000. Byte-granular aims do not help.

## 2. Face field map (leak-time, v51+ probe — init no longer stomps 0..15)

| offset | value | notes |
|---|---|---|
| +0x00 | small int (`1`) | **bmalloc free-list node** — `free()` writes it over the vtable. The face's primary vtable is unrecoverable |
| +0x08 | 0 (or our L2 stamp post-PREP) | refcount area — destructor-released; PREP stamps L2 here to keep the face immortal |
| +0x10..+0x50 | 0 | destructor-nulled RefPtr members |
| +0x18 | 0 → registry ptr | the **add** path creates the client-registry object and stores it here (observed 0 → `IMPL` value). The registry is virtually dispatched — forging it needs a vtable we cannot read |
| +0x20 | 0 (pre-aim) | real `m_ranges` data pointer (NULL — face deleted); AIM-META overwrites with our aim |
| +0x28/+0x2C | — | range count / capacity |
| **+0x58** | **L1** | **FontFaceSet pointer, full 64-bit width — survives free + reclaim. Confirmed every run** |
| +0x68 | L2 | second survivor pointer |
| +0x80 | `0x30000` | survivor scalar (our init writes `w[0x82]=3` — same qword; distinguish by run) |
| +0x90 | plants | our `(0x2010, 0x2011)` marker pair |

## 3. Allocator behaviour (empirical)

* **PS5 ArrayBuffers do not zero-fill reused chunks** — survivor fields pass
  through the reclaim intact (proof: +0x58 = L1).
* **bmalloc `free()` overwrites chunk+0x00 with a free-list node** (encoded
  pointer, observed `1`). This destroys the vtable slot of *every* freed
  object, in every size class tested (64/128/192/256/320).
* Destructors null their RefPtr members; raw pointer/scalar fields survive.

Consequence: **residue fishing for code pointers is closed** — tested across
five size classes with a mixed spray (every 5th buffer 0xC0 as the face anchor,
rest cycling 64/128/256/320). `RESIDUE`/`HPTRS` beacons found only our own
writes and the face's survivors.

## 4. Established engine behaviours

* `fonts.check` never dereferences `RangeData.fontData` (thousands of aims with
  a null/garbage fontData field, zero crashes).
* `fonts.load` **does** dereference `fontData` (synchronous crash with a
  zero-filled fake `SegmentedFontData` — null vtable). With the face's ranges
  aimed at a *real* engine `RangeData` (R-hit), load + glyph rendering are
  fully stable and write nothing into the spray.
* The engine **reads** through `fontData` but no observed path *writes* through
  it → fontData write-primitive: dead.
* The add/delete pair (the old forge trigger) inserts into whatever `+0x18`
  points at, but that object is virtual — forging requires an unreadable
  vtable → forge: parked.
* Deferred UAF write: the font cache holds a stale face pointer after free and
  writes into the reclaimed buffer (the `1` at +0x00). Uncontrolled.

## 5. Where this leaves the chain (STAGE 5 = PLATFORM)

Stable, crash-free, repeatable userland platform:

1. Stage-1 FontFace UAF leak (100%)
2. Canvas reentrancy alias → full bidirectional R/W on the face (100%)
3. `fonts.check` read oracle — u32 pairs, window `[0, 0x10FFFF]` (70%)
4. FontFaceSet pointer `L1` and companion `L2` at full width, every run
5. Face-field JS R/W (the alias) — the only JS↔engine bridge
6. Mixed-class spray + rc-stamped bridge (size-agnostic slot discovery)

Gates (not reachable with current primitives): WebProcess module base (needs a
readable code pointer), kernel R/W (needs the kernel dump), zetaHEN offsets.

## 6. Probe internals cheat-sheet

* Spray: `K=256`; every 5th buffer 192 B (face class), else cycle 64/128/256/320.
* `PREP` stamps every buffer head `rc = k+0x100` (full u32, kills the old
  `0x80`-byte negative-from bug) **except bufs[0]** (vtable area preserved);
  `+0x08 = L2` (immortality), `+0x20..0x2F` zeroed for the aim.
* Bridge: every M-hit decodes via `read32fast` (13 probes, window
  `[0, 0x2011]`); accept `idx ∈ [0x100, 0x1FF]` + JS-byte verify.
* Plants at `+0x90` decode `0x2010` → plant-derivation probes `X-0x90`.
* Write detection = pre-op snapshot vs post-op diff, hi32 = 0x10 only.
* Sweep: `[L1-0x2B0000, L1)` + `[L1, L1+0x400000)` adaptive, extensions
  `up1..up7` (→ L1+32 MB) then `down1..down2`.
* Beacon log: `captures/beacons_20261123.log`, JSON lines
  (`time`/`ip`/`marker`/`body`), parse `marker` field, split runs on gaps >20 s.

*— ZigZag / zetaHEN research, Ziggy PS5 Community & MikePinku (pinkythegawd).*
