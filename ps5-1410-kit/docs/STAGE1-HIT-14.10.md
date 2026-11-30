# Stage-1 HIT — live calibration data (PS5 firmware 14.10)

> **STATUS 2026-11-23: FULL BIDIRECTIONAL R/W CONFIRMED ON-LIVE-CONSOLE.**
> Complete chain executed by MikePinku's PS5 14.10 (`PlayStation 5/14.10`,
> AppleWebKit/605.1.15) via this kit's host + AUTO CHAIN page (v6):
>
> `U6-LEAK` → `C2-LEAK-LINKED` → `C2-TRIGGER same=false` → `C2-SPRAYED n=80`
> → `C2-CHANNEL-OK` → `C2-WRITE-OK` → `C2-ALIAS-FOUND spray[0]`
> → `C2-REVERSE-OK` (FULL BIDIRECTIONAL R/W) → `C2-PROP-ALIAS` → `C2-ALIVE`
>
> The chain: FontFace UAF leak (stage 1) + Canvas getContext() reentrancy
> UAF / CVE-2026-43720 (stage 2, p553 recipe). Beacons persisted in
> `host/captures/`. This matches the earlier research-rig validation of
> p553 (2026-10-26) and is now independently reproduced on a second console.

Source: live console via `host/www` variant battery, beacons in `host/captures/beacons_20261123.log`.
Console UA: `Mozilla/5.0 (PlayStation; PlayStation 5/14.10) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15`

## Winning trigger recipe (round 0 of the battery, reproduced 5/5)

- p563 FontFaceSet::load UAF recipe: `document.fonts.load('1em f0, s0', 'AB')`
- K = **8** allocations per size class (16/32 not needed)
- first scan delay = **60 ms**, then **repeated re-sweeps** (the one-shot scan
  from the original stage-1 was the failure mode; the reclaim hit shows up on
  a resweep window)
- `document.fonts.check('1em s0')` after allocations (present in the winning variant)
- reclaim lane = **192-byte class** (`RECLAIM_BYTES = 192`), reclaim index b37

## Freed-structure layout observed (192-byte chunk, 5 independent triggers)

| Offset | Value | Bytes (LE) | Notes |
|--------|-----------------|--------------------|-------|
| +0x00 | `0x000000000001` | `01 00 00 00 ...` | flag/enum, stable |
| +0x58 | `0x0010008e2900`, `0x0010008e27c0`, `0x0010008e65e0`, `0x0010008e67c0` | `?? ?? 8e 00 10 00 00 00` | WebKit heap pointer, variance ~0x3E00 across triggers |
| +0x68 | `0x0010007dee40`, `0x0010007e32d0`, `0x0010007e3fa0`, `0x001000160230`, `0x001000160170` | | second pointer, two sub-regions (0x7E- and 0x16-prefixed) |

All observed pointers live in the `0x0010_00xxxxxx` process region (WebKit
JS heap / object heap). This is the stage-2 calibration payload: the canvas
alias stage can now be aimed at the `+0x58` neighbor region.

## Known post-hit behavior

- The page reloads (WebProcess crash) between battery rounds after a hit.
  Battery is now set to stop cleanly after the first hit (one hit per page
  load). Stage-2 work must assume a fresh page per calibration round.
- All other size classes come back zeroed; only b37/s192 carries engine data.

## Hit inventory (session 2026-11-23, 14 clean triggers)

- Reclaim lane index varies run-to-run: **b35 or b37**, structure always the
  192-byte class with the same `+0x58` / `+0x68` pointer slots.
- `+0x58` pointer range observed: `0x0010008e27c0` .. `0x0010008ea900`
  (span ~0x8100). `+0x68` alternates between the `0x0010_007E_xxxx` and
  `0x0010_0016_xxxx` sub-regions.
- Battery now stops cleanly after the first hit (post-hit rounds crashed the
  WebProcess and reloaded the page).

## Full chain runs (v5, 2026-11-23)

Two complete AUTO CHAIN runs landed with full telemetry:

- Run 1: `p58=0x10008D4B50` → `C2-LEAK-LINKED` → `C2-RECLAIMED-64: no-alias` → `CH-DONE`
- Run 2: `p58` in the `0x0010_0016_xxxx` sub-region → same sequence

`no-alias` is expected for the old simplified C2 (new contexts initialize
fresh state, so the lineWidth marker cannot alias). The real trigger is the
getContext() reentrancy (CVE-2026-43720), which the repo already validated
on-device: `docs/CANVAS_REENTRANCY_AUDIT_2026-10-19.md` records p553 full
bidirectional R/W on 14.10 (2026-10-26, User Guide DNS spoofing delivery).

## Next steps

1. Stage-2 canvas alias calibration using the leaked `+0x58` region pointers.
2. Convert leak -> arbitrary read/write via the C2 canvas stage (beacons
   `C2-START` / `C2-RECLAIMED-64` / `C2-AWAIT-OFFSETS` already in place).
3. Feed ShellUI offsets into zetaHEN `zetahen_kernel_flags.c` (four-write
   recipe) once kernel R/W lands; 14.10 DATA_BASE offset `0x0DA4064` pending
   verification against a kernel dump.

---

**Update 2026-11-23 (late sessions):** stage 2 confirmed stable end-to-end
(load + glyph paths crash-free with real engine range data). Full field map,
allocator findings (no-zero-fill reuse, free-node vtable destruction) and the
closed avenues list: see `FACE-ANATOMY-14.10.md`.
