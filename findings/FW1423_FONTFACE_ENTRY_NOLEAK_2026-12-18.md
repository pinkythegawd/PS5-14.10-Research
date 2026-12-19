# FW 14.23 — FontFace UAF entry: NOLEAK verdict (retail console, 2026-12-18)

Status: **reporter-grade negative result**. The galberik-family FontFace UAF
(WebKit ARW stage, `exploit/webkit/arw.js` + `probes/fw1423/f1-base-magic.html`)
does NOT reclaim on retail PS5 FW 14.23 (console 192.168.2.197, PC server
192.168.2.139, User's Guide delivery via dns_hijack + host.py --port 443).

## Evidence (two independent implementations agree)

### A. f1 ELF/base probe (`probes/fw1423/f1-base-magic.html`) — ~20 boots
- Res-n2 resolves; scan of sprayed buffers for engine pointers at +0x58 (L1)
  and +0x68 (L2) finds **nothing**: every boot ends `F1-NOLEAK`.
- Geometries swept: stock K=32/PW=80, k=300/pw=300, k=1000/pw=500.
- Log: `details/fw1423_f1_noleak_20261218.log` (21× F1-NOLEAK, 21× F1-RES).
- Repo's own leak probes p578/p579 also NOLEAK on 14.23.

### B. Full chain (`exploit/host/document/en/ps5/` → arw.js) — 11 boots
- Boot geometry 800/300 (3 boots) and galberik bench geometry 1700/2000
  (8 boots, staged arw.js constants patched for the test only).
- Trigger + reentrancy machinery ALIVE every boot:
  `SCAN_ENTER resolved=true|then=true|thenJob=true|...|stages=0`
- Winner scan finds zero reclaimed carrier tables every boot:
  `VERDICT INCONCLUSIVE_THENABLE_WINNER_MISS`.
- Log: `details/fw1423_chain_noleak_20261218.log`.

## Interpretation
Sony patched the **free/reclaim behavior** of the FontFace load path on
14.23, not the JS surface: `load()` still resolves, the then-getter still
reenters (`then=true|thenJob=true`), but the dangling table field is never
reclaimed by sprayed objects. This matches upstream galberik's stance
("14.20+ patched, not supported") and the kernel-side note that 14.22+ is
hardened (`kernel-recon/OFFSETS_14.22_AND_1400_PORT.md`).

## Caveats / open items
- ISSUE_371 reporter (14.23, galberik-family) reached CAL_ADD with stages=12
  and faceSpray=301, but their winner had a **zeroed head** (+0x00..+0x1F)
  with only +0x58/+0x68 pointers — triage
  (`findings/ISSUE_371_1423_CAL_ADD_TRIAGE_2026-12-12.md`) ranked head
  mismatch first. Our 11 boots show no reclamation at all, so their "winner"
  was likely a false positive of a different alias. Not contradictory.
- STATE.md references a private-community "14.23 USERLAND PASS" video
  (galberik-family, NotificationRequest sizeof 0xC30) — source unavailable,
  technique unknown; likely a device-ioctl vector (dmem/gc/dce), not this
  WebKit path.
- Consequence: `exploit/firmware/offsets/14.23.js` and
  `exploit/firmware/calibration/14.23.js` stay scaffolds. No WebKit-stage
  offsets can be derived on 14.23 until a live primitive exists.

## Next step — DONE 2026-12-18 (same session)
Validated the legacy p553 canvas-UAF claim with
`probes/fw1423/f3-canvas-discriminator.html`: **11/11 rounds RW_CONFIRMED**
on retail 14.23 (CVE-2026-43720 is NOT patched for this vector). See
`FW1423_CANVAS_RW_CONFIRMED_2026-12-18.md` and
`details/fw1423_f3_canvas_rw_20261218.log`. The canvas channel is now the
live measurement primitive for 14.23 offset derivation.