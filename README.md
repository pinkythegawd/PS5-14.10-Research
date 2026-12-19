# PS5 FW 14.23 — WebKit research (14.23-only extract)

Self-contained extract of the **fw1423** track from
[ZigZagBoi1/V14.00-v14.23-Research](https://github.com/ZigZagBoi1/V14.00-v14.23-Research)
(opened as [PR #382](https://github.com/ZigZagBoi1/V14.00-v14.23-Research/pull/382)):
everything needed to reproduce the 14.23 probe loop on a **retail PS5 FW 14.23**,
nothing else. No 14.00/14.10 history, no shared ancestry with the full repo.

## Status (2026-12-19)

- **Entry:** FontFace UAF = **PATCHED** (no leak) · Canvas2D **CVE-2026-43720** UAF = **ALIVE**
- **Primitive:** constrained **bidirectional R/W** via same-type Canvas2D spray (f3, 11/11) —
  matrix a–f, lineWidth, miterLimit, globalAlpha, lineDashOffset + 8 string channels;
  `inner.canvas === sprayCanvas`; pixels shared; double-UAF → adjacent spray[N]/[N+1]
- **14.23-specific:** shadow fields (shadowBlur/sox/soy) DO alias (f5, 5/5) — contradicts
  14.00/14.10 prior art; E-ADJACENT gap=1 deterministic every boot
- **Crash map:** f7 — 4 deterministic SEGV channels (bmr.canvas, transfer+getImageData,
  createImageBitmap-on-confused, drawImage/fill); `getContext('2d')` post-trigger → null ·
  f8 — pre-reclaim reads of the dangling context SEGV 13/13 (same-type spray REPAIRs) ·
  f9 — state-stack underflow GUARDED 7/7
- **Info leak: EXHAUSTED (negative).** f4–f9: every in-repo same-CVE channel closed/guarded.
  f10: the pre-registered two-arm APNG experiment (see
  `findings/PASTAWITHPESTO_CROSSREF_2026-12-05.md`) — 4/4 boots, every scan
  `groom=0 ptrs=0 oddPixels=0`, decoder tolerant, control holds ⇒ the contested V674
  overread claim joins the dead list at the tested malformation classes.
  External kernel route (zecoxao prolapse gist, archived in `details/external/`):
  kernel-side AIO double-free, **patched in 14.20** (dead on 14.23), no WebKit content.
- **Consequence:** `exploit/firmware/offsets/14.23.js` + `calibration/14.23.js` ship as
  **DO-NOT-RUN-NATIVE / uncalibrated** scaffolds. Offset derivation requires an info-leak
  primitive that no known technique — in-repo or external, WebKit or kernel — currently
  provides on retail 14.23.

## Runbook (retail PS5 + PC on one LAN)

1. **Console DNS → your PC.** PS5: Settings → Network → Set Up Internet Connection →
   **Custom** → manual DNS, Primary = your PC's LAN IP (e.g. `192.168.2.139`).
   Allow Python through Windows Firewall.
2. **Terminal 1 — DNS hijack (DNS only, port 53):**
   `python tools/browser_runner/dns_hijack.py --ip <YOUR_PC_IP>`
   (Do NOT use the old `dns_server.py` — it blocks Sony login domains and the console
   shows "Can't connect to the internet.")
3. **Terminal 2 — HTTPS server:** `python tools/browser_runner/serve.py --port 443`
   (restart after any route edit; uses the bundled `server.crt`/`server.key`).
4. **Console:** open `https://manuals.playstation.net/document/en/ps5/` — the guide
   **caches aggressively**, fully close/reopen per iteration. A WebProcess SEGV
   auto-reloads it ~1.5 s later (one run can log multiple boots).
5. **Probes:** go to `/launcher.html` and tap a button (`/f1`…`/f10`, `/p635`, `/p629`).
   Every probe beacons to the server; logs land in
   `tools/browser_runner/beacon_logs/capture-*.jsonl`. Attach the log when posting results.

Console UA: `Mozilla/5.0 (PlayStation; PlayStation 5/14.23) AppleWebKit/605.1.15
(KHTML, like Gecko) Version/17.0 Safari/605.1.15`

## Layout

| Path | What |
|---|---|
| `probes/fw1423/` | f1–f10 probe suite + README (the experiments) |
| `probes/phase13_webkit/p635…` / `p629…` | the two upstream embeds the f-series ports from |
| `findings/FW1423_*.md` | verdicts + final 14.23 status (start here) |
| `findings/PASTAWITHPESTO_CROSSREF_2026-12-05.md` | external-claim grading + pre-registered experiments |
| `findings/PROLAPSE_CANVAS_UAF.md` | the canvas UAF primitive (CVE-2026-43720) lineage |
| `details/fw1423_*.log` | 12 beacon-capture logs (the evidence) |
| `details/external/` | archived zecoxao prolapse gist + assessment |
| `exploit/firmware/{offsets,calibration}/14.23.js` | DO-NOT-RUN-NATIVE scaffolds |
| `tools/browser_runner/` | the probe loop: `serve.py`, `dns_hijack.py`, `launcher.html`, certs |

## Links

- Upstream repo: <https://github.com/ZigZagBoi1/V14.00-v14.23-Research>
- This work as a PR: <https://github.com/ZigZagBoi1/V14.00-v14.23-Research/pull/382>
- pastawithpesto 14.10 chain (V674 claim — falsified on 14.23 by f10):
  <https://github.com/pastawithpesto/PS5-14.10-Jailbreak-Research>
- zecoxao prolapse gist (kernel AIO, patched 14.20):
  <https://gist.github.com/zecoxao/80dff057233c1f203352ff8bf317294d>