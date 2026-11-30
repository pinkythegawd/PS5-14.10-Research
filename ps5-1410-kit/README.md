# PS5 14.10 WebKit Exploit Kit

Self-contained delivery kit for the WebKit-only 14.10 chain built from the
research in this repository. **No Lua loader is used anywhere in this kit** —
no TCP 9026 lane, no save-game exploit, no Lua probes are bundled.

```
ps5-1410-kit/
├── host/                 local host: HTTP exploit delivery + DNS with PSN blocking
│   ├── server.py         one process: HTTP :80, DNS :53, beacon capture
│   ├── setup.ps1         one-time setup (firewall, python, optional downloads)
│   └── www/
│       ├── index.html    launcher (exploit button + full probe list)
│       ├── beacon.js     sync-XHR beacon helper (p446/p563 recipe)
│       ├── exploit-1410.js   stage-1 FontFace UAF leak + calibration + stage-2 gate
│       ├── probes/       ALL 435 WebKit probes (HTML/JS) from the research
│       │                 tree (phase13_webkit etc.) + manifest.json
│       ├── payload/      drop zetaHEN payload ELFs here (console pulls them)
│       └── zeta/queue.json   payload hot-swap queue read by the zetaHEN daemon
├── zetaHEN/              **zetaHEN** — fork of etaHEN (GPLv3)
│   │                     by the Ziggy PS5 Community (Discord) + MikePinku
│   │                     (pinkythegawd on GitHub); full etaHEN source fork
│   ├── source/           forked daemon/Toolbox/etc. incl. zetaHEN modules:
│   │                     banner, kernel-flags layer, one-click host loader
│   └── 1400_1410/        standalone 14.00/14.10 bring-up ELF
└── payload-elf/          (next milestone, skeleton) debug-settings jailbreak
                          ELF + kernel dumper, built with ps5-payload-sdk
```

## 1. Hosting the WebKit exploit

On the server PC (Windows or Linux, Python 3.7+, stdlib only):

```sh
cd ps5-1410-kit/host
python server.py                 # auto-detects LAN IP
# or
python server.py --ip 10.0.0.80
```

This starts HTTP on port 80 and DNS on port 53. Captured probe beacons land in
`host/captures/beacons_YYYYMMDD.log` (one JSON per line).

## 2. One-time setup on the server PC (Windows)

Run in PowerShell:

```powershell
cd ps5-1410-kit\host
.\setup.ps1            # self-elevates to admin
```

It opens Windows Firewall inbound for **UDP 53 (DNS)** and **TCP 80/8080 (HTTP)**
— without those rules the PS5 gets no answer from this PC, falls back to its
secondary DNS, and loads the **real** PlayStation user guide. It also verifies
Python and (optionally) downloads the older Relapse/etaHEN fallback payloads
into `www/` (`-SkipDownloads` to skip).

## 3. DNS to put on the PS5

PS5 > Settings > Network > Settings > Set Up Internet Connection > your network >
Advanced Settings:

* **DNS Settings:** Manual
* **Primary DNS:** `<server PC IP>` (e.g. `10.0.0.80`)
* **Secondary DNS: `<server PC IP>` as well** — same value, so the console can
  never fall back to a real resolver and reach the genuine PlayStation servers

Then **restart the PS5 once** (clears its DNS cache). If the guide was opened
recently, its cached entry may otherwise still point at the real server.

The DNS server intercepts:

| Domain | Answer | Purpose |
|---|---|---|
| `manuals.playstation.net` | server IP | opening **User's Guide / Helpful Info** loads the exploit page |
| `*.playstation.net`, `*.playstation.com`, `*.sony*`, `*.sce.net` | `0.0.0.0` | **PSN, store, trophy sync, update + telemetry servers are BLOCKED** (no phoning home, no auto-update) |
| everything else | forwarded upstream | normal internet browsing |

To extend/adjust the block list, edit `HIJACK_DOMAINS` / `BLOCK_SUFFIXES` in
`server.py`.

**If you still land on the real PlayStation guide:**
1. Make sure the server is running (`python server.py --ip <IP>`) and watch the
   `[dns]` log lines while opening the User's Guide on the PS5. If **nothing**
   is logged, the console is not reaching this PC's DNS at all — firewall rule
   missing, another service bound to port 53 (Pi-hole/antivirus DNS proxy), or
   a router/DHCP option overriding the manual DNS.
2. IPv6 is handled: AAAA queries for hijacked/blocked domains are answered
   authoritative-empty by this server, so the console cannot route to the real
   guide over IPv6.
3. Restart the PS5 to clear its DNS cache, then open the guide again.

## 4. Running the exploit

1. Open **Settings > User's Guide / Helpful Info** on the PS5 (or navigate the
   browser to `http://<server-ip>/`).
2. Press **STAGE 1**. The page runs the device-tested chain:
   * FontFaceSet UAF trigger (p563 recipe, `FontFaceSet::load` + `then` getter
     frees the CSSFontFace inside the iterateClients window)
   * 13-size-class ArrayBuffer reclaim sweep, reports engine-written pointers
     (`+0x58` / `+0x68` on 14.10) via beacon
   * vtable calibration rounds (p564 recipe) for firmware-specific offsets
   * Canvas same-type alias stage gate (CVE-2026-43720, p553/p554d recipe)
3. Press **LIST ALL PROBES** for the full probe suite (435 files). HTML probes
   run standalone; JS probes are meant for the runner/console lane.

## 5. Next milestones

* **Stage 2 (device calibration):** one run on a 14.10 console produces the
  beaconed dump used to fix the Canvas state-stack offsets → full R/W.
* **`zetaHEN/`:** your fork of etaHEN (GPLv3) — full source fork
  with the 14.00/14.10 kernel-flags layer (`DATA_BASE + 0x0DA4064` on 14.10,
  unverified offsets **refused** at runtime), one-click payload hot-swap from
  this kit's host, and daemon-side modules ready for the R/W primitive.
* **`payload-elf/`:** the debug-settings jailbreak ELF (ps5-payload-sdk).
  Skeleton is in place with the patch-table structure and verify-bytes so a
  wrong firmware build is refused; offsets come from the calibration dump.
* **Kernel dump:** implemented inside the payload ELF
  (`src/kernel_dump.c`) — chunks the kernel image back to this host over
  `/beacon/KDUMP-*` or to `/data` for USB. Analysis tooling already exists in
  the research tree (`tools/v1360-dumper/`, `docs/KERNEL_DUMP_ANALYSIS.md`).

### Research docs

* `docs/STAGE1-HIT-14.10.md` — Stage 1 leak, live confirmation record
* `docs/ORACLE-605.1.15.md` — the `fonts.check` oracle, cracked on 605.1.15
* `docs/FACE-ANATOMY-14.10.md` — face object field map, allocator findings
  (no-zero-fill reuse, free-node vtable destruction), closed avenues,
  STAGE 5 platform summary

## 6. Honest status (matches the research tree)

📊 Project status: ~65%

| Component | Status |
|---|---|
| Host server + DNS + HTTPS delivery | 🟩 95% — + vendored Galberik stage, interop-tested |
| Stage 1 — WebKit leak | 🟩 100% |
| Stage 2 — WebContent R/W | 🟩 100% |
| Read oracle (arbitrary-read escalation) | 🟨 70% |
| WebProcess module base | 🟩 100% — Galberik userland chain (client address point, on-device) |
| WebKit native calls (ROP, uid 1) | 🟩 100% — Galberik CFI-valid callback + returning pivot |
| Kernel-offset provenance (14.10 four-write) | 🟨 85% — SDK v0.50 row + 13.60 row dump-verified; live 14.10 read pending |
| Kernel read/write (14.00/14.10) | 🟥 10% — needs kernel dump / kernel primitive |
| zetaHEN daemon + shell UI | 🟨 75% — offsets pending; originals-snapshot + texture gate wired |
| Debug settings ELF / kernel dumper | 🟨 80% |

* Confirmed on device (14.10, beacon-verified): FontFace UAF reclaim heap leak,
  Canvas same-type alias with full bidirectional R/W, the `fonts.check` read
  oracle (cracked live on WebKit 605.1.15), and the FontFaceSet pointer read
  at full 64-bit width (`face+0x58`) via the face-memory alias.
* New (2026-11-24 session): Galberik Userland vendored and host-integrated
  (STAGE 6) — full WebKit chain incl. libSceNKWebKit + libkernel bases and
  synchronous native calls, beacon-interop-tested against our capture log.
  SDK v0.50 offset table verified against the public 13.60 live dump;
  14.x four-write row = pre-14.20 provenance + shared-block claim; runtime
  layout mapped (rel.ro inline, DATA_BASE = text end, RX span 0xCE0000).
* Not yet demonstrated: kernel R/W on 14.00/14.10 — still gated on the
  kernel primitive / kernel dump; nothing here claims otherwise.
