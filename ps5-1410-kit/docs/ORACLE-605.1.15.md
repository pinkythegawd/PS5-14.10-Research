# fonts.check Oracle — live on WebKit 605.1.15 (PS5 14.10, retail)

Session 2026-11-23 (late), console `10.54.248.192`, all beacons in
`host/captures/beacons_20261123.log`. Probe: `host/www/probes/p5-oracle-test.html`
(v3–v8), driven from the kit launcher's STAGE 5 button.

## Confirmed on this build (605.1.15 / Safari 17.0)

1. **The check oracle channel is LIVE.** Forging the freed CSSFontFace's
   `+0x20` (m_ranges data pointer, p690 layout) + `+0x28`=count=1 makes
   `document.fonts.check('1em <fam>', c)` return aim-dependent results.
   The interval reconstructed by binary search (boundary()) changes when the
   aim changes AND when heap content changes between runs (spray markers
   `0x1000+k` appear as read values). This was previously proven only on the
   bench's WebKit 616.1.27.
2. **Oracle face auto-detection works**: exactly one family (zz0 or zz1,
   alternating run-to-run) shows a PRE→AIM pattern change; the freed face is
   reliably identifiable.
3. **The read is aim-following but NOT the naive pair read.** Contradiction
   test: if semantics were `(u32@aim, u32@aim+4)`, then `to(aim)` must equal
   `from(aim+4)` (same word). Measured: `to(B0)=BIG` vs `from(B4)=0` — violated.
   Working hypothesis: the engine indexes range entries as a function of the
   probe character (boundary() mixes reads from different effective addresses).
4. **`+0x58` is NOT the read pointer** (v7 slide test: intervals invariant
   under ±8/±16 slides and under retarget to L2/L2+8).
5. **`+0x10` is a dereferenced field** — nonzero values there crash the page
   during `family` setter / re-add (v6 crash, reproduced). Keep `+0x10 = 0`
   until after the face is parked.
6. **Safe prep for the freed face** (from p691b, confirmed on this console):
   `+0x00=2, +0x08=L2 (valid WeakPtrImpl*), +0x82=0`, ranges inert
   (`+0x20=0, +0x28=0, +0x2C=0`) — rename + re-add survive 100%.
7. **Read window crosses the spray region**: marker `0x1001` (buffer #1's
   `+4..+7` marker) surfaced as a read value at period-8 aim residues
   (v5 B-sweep: aims L1+7/0xF/0x17). Read window appears pinned to buffer
   STARTS (+4..+7); the +0x90 tail plants never surfaced.
8. Range stride is 8 bytes (period-8 structure in both sweeps).
9. Full 61-point ladder (v8, aims `L1+7+8m`, m=−10..50) completed; values
   beaconed as `P5-L<m>-<from>,<to>` — small ints (0/1/257/769/4097), exact
   to-reads (0xFFFCB, 0xFFFEA, 15), sporadic ERR rows.

## Data available for offline model fitting

- v5 byte sweep: 56 points, 1-byte granularity, `L1-0x10..L1+0x17` + `L2+0..0x0F`
- v8 ladder: 61 points at residue `L1+7 mod 8`, span 488B
- Both runs have their exact L1/L2 values beaconed; spray layout fully known
  (markers at +4, plants at +0x90, engine writes at +0x00/+0x58/+0x68/+0x85,
  prep writes at +0x00/+0x08/+0x10/+0x82)

## Arena hunt (v13–v15)

- v13 swept L1±2.5KB: found our table's metadata `(dc=0, kc=1)` at `L1−0x10`
  (p690 layout CONFIRMED live), system font unicode-range arrays (triples at
  24B stride, e.g. `(0x2000, 0x206F)`), and other 80B table impls
  (`(dc=1, kc=1)` at 80B stride).
- Readability law (from PTRB=−1): a pair is observable iff `from ≤ to`.
  Pairs with `from > 0x10FFFF` are invisible; `to > 0x10FFFF` is only
  classifiable ("≥"). m_ptr straddle at `L2+0xA` failed because the
  following qword's n1 < 0x10 that run — retryable.
- v14 (192B stride, 2/24 phases) + v15 (8B stride, all phases, ~114KB:
  `[L1−32K, L1+48K]`, `[L2±16K]`): **no marker pairs found** — the spray
  arena is deeper in the heap. L2 can sit ~528KB below L1 (run-dependent),
  so size-class arenas are widely scattered.
- v16 plan: ~1MB sweep below L1 / below+above L2 at 8B stride, cheap filter
  `chk(0x2010)` + collision-free confirm `chk(0x2012)=T` (marker `to=0x2011`
  vs font ranges which also cover 0x2012).
- IMPORTANT sweep-code note: v15 emitted 8 aims per beacon (j+=8 bug);
  idx = tag−8+(g−1). Markers display as `M..`, font ranges as `M2.`,
  engine straddles as `M2C`/`..C`.

## BREAKTHROUGH (v9–v12, session 2026-11-23 late): the read law is SOLVED

1. **Inverted-pair semantics**: `chk(c) = NOT (from ≤ c ≤ to)` where
   `(from, to) = (u32@X, u32@X+4)` and `X` = the aim we write to `+0x20`.
   Proof: v10 aims m37/m39 = `1000001`/`1000000` = pairs `(1,1)` (our sprayed
   count words at buffer `+0x28/+0x2C`) and `(1, 0xFFFFFFFF)` (Deleted bucket).
2. **DIRECT-AIM confirmed (v12)**: aims 2 bytes apart (`F2/F4/F6`) give three
   different valid reads — the pair is read at EXACTLY the aimed address,
   misaligned straddle reads included. No 8-byte truncation.
3. **Width law**: any u32 < 0x10FFFF readable via binary search on the from
   boundary. For WebProcess pointers `0x00000010_xxxxxxxx` at `P`:
   `u32@(P+2) = 0x100000 + (b2 | b3<<8)` — always ≤ 0x10FFFF → **bytes b2/b3
   of any engine pointer are readable at any address**.
4. **L2 = live WeakPtrImpl**: `W0` = pair `(1, ≥0x10FFFF)` (rc=1);
   `W8` = invalid pair `(lo32, 0x10)` = the exact signature of a non-null
   WebProcess pointer (m_ptr alive); `W32` = `(0,0)` zeros.
5. **v6 crash root-caused**: `+0x10..+0x17` of the hit buffer is dereferenced
   during `family` setter — nonzero plants there kill the page. Poison zone
   `+0x18..+0x48` also kills on scan writes (v10 repro crash at `+0x1C`).
   The hit buffer is a LIVE face struct; only non-hit buffers are safe to edit.
6. v9 10-char × 61-aim bitstring calibration + v10/v11/v12 validation data in
   `host/captures/beacons_20261123.log`.

## Next steps (v13+)

1. v13: spray-address scan (aim sweep for the `(1,1)` count-pair signature at
   every buffer's `+0x28`) → JS↔address map of our own allocations = the SELF
   leak; plus m_ptr b2/b3 via straddle binary search at `L2+0xA`.
2. v14: locate the CSSFontFaceSet (m_ptr target) by content scan near L2;
   cross-verify with hit-buffer pointer inside the set's table.
3. Full-width b0/b1 of pointers: engine-written pointers into JS-readable
   buffers (+0x58/+0x68 pattern) or Canvas C2 forgery path (stage 2 alias).
4. VP = vtable − RVA once the set's vtable pointer is reachable.

## Original next-steps sketch (superseded by the sections above)

1. Fix the probe character: replace boundary()'s binary search over c with
   **single-c bitstrings** — for each fixed c in a small set (0, 1, 0x41,
   0x1000), sweep the aim across the ladder and record chk(c) per aim. Each c
   then samples memory at `data + f(c)*8` — the per-c address law becomes
   measurable (f(c) constant per c).
2. Once f(c) is known, reads become addressable: aim + f(c) compensation =
   arbitrary u32 read (values ≤ 0x10FFFF directly; larger via high-word tricks
   per the 2026-11-18 session's LEAKPIN model).
3. Then walk: buckets → WeakPtrImpl (+8 = m_ptr) → CSSFontFaceSet* → vtable
   → VP → WebProcess base (repo hard blocker #1, issue #174).
4. Cross-check VP low-12-bits against the known `0xB28` signature.

---

**Update 2026-11-23 (late sessions):** the walk in step 3 is superseded — see
`FACE-ANATOMY-14.10.md`. The face primary vtable is destroyed by the bmalloc
free-node on every freed chunk (all size classes tested); pointer low bytes are
outside the codepoint window by construction. The FontFaceSet pointer is
confirmed directly at `face+0x58` (full width) via the alias instead.
