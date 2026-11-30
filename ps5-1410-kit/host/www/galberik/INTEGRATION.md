# Galberik Userland — vendored copy

Source: https://github.com/Andrew-dll/galberik-userland
Vendored commit: `f453bcfe382e93b473bd7420fb8ee31bf1429ebf` (2026-11-29,
"Add prominent not-a-jailbreak warning"). MIT licensed — see `LICENSE`;
upstream credits: Andrew-dll, 0xyg3n, jordyidk, timytookatimber (14.00
offsets + testing), 5a796d (14.10 offsets + testing).

## What this is

A complete WebKit userland chain for PS5 13.60/14.00/14.10:
`FontFaceSet::load` re-entrancy UAF (WebKit bug 312202, upstream fix
`db05eacaeb0c`) → arbitrary userland read via CSS serialization →
libSceNKWebKit module base from the client address point → CFI-valid
client callback (real relocation-backed vtable `wk_fake_client_vtable`) →
returning stack pivot → synchronous ROP → `getpid` +
`sceKernelSendNotificationRequest`, plus a POC API (`poc_syscall`,
`poc_call`) for arbitrary native calls from JavaScript.

14.00 and 14.10 share byte-identical NKWebKit LOAD segments (verified
upstream), so the WebKit offsets are shared; `libkernel` offsets are
aligned and runtime-probed (`LK_PROBE`).

## ZigZag integration notes

### galberik_host.py (modified upstream host.py)

`host/galberik_host.py` = upstream `host.py` modified for the kit. Kept:
HTTPS chain serving, fake-DNS subprocess, locale rewrite, beacon printing,
POST dump handling. Added:

* **zetaHEN loader**: a plain-HTTP listener (:80) answering the daemon's
  pull protocol (`zetahen_host_loader.c`): `GET /payload/<name>.elf` from
  `www/payload/` and `GET /zeta/queue.json`. Upstream's host had no port-80
  listener, so the daemon could never pull.
* **Full capture**: every DNS line (piped from the fakedns subprocess),
  every page hit (with UA — carries the console's firmware string) and
  every beacon are persisted as JSON lines into `host/captures/`, in the
  SAME schema `server.py` writes — one parser covers both hosts.
* Threaded HTTPS (upstream = single-threaded server), missing
  `/document/...` guide subpaths fall back to the chain index,
  private-IP warning for external hosting.
* Tested live: HTTPS chain page 200, missing-subpath fallback 200,
  `/payload/zetaHEN.bin` 200 (2,666,768 B), queue.json 200, beacons on
  both listeners 204 + persisted, fake-DNS hijack + forward lines captured.

External hosting for Discord testers: see `host/EXTERNAL-HOSTING-GUIDE.md`.

* Served by our host from `www/galberik/`. Entry page:
  `/galberik/document/en/ps5/index.html` (the page cache-busts its own
  `src/main.js`, so a reload is enough after edits).
* Beacons: the chain sends `navigator.sendBeacon('/beacon/<tag>', data)` —
  identical route to our server's handler, so `VERDICT`, `LOG`,
  `SETTER_RETURN`, `PIVOT_POST`, `POC`, `STAGE_STOP` land in
  `host/captures/beacons_YYYYMMDD.log` as JSON lines automatically.
* Host: `host.py` in the upstream repo is standalone (HTTPS 443 + fake
  DNS 53 + beacon print). Our `host/server.py` already covers all three
  roles (HTTPS 443, DNS 53 with PSN blocking, JSON-line beacon capture),
  so we serve the vendored tree instead of running their host.
* Scope: userland only (WebContent, uid 1). No kernel R/W, no ELF loader.
  The kernel-side gates (kernel primitive, verified 14.00/14.10 kernel
  offsets) are unchanged; this closes the userland half of
  `ps5-1410-kit/docs/DUMP-FROM-WEBKIT-ROADMAP.md` (gap #1: module base).
* Cert: the upstream self-signed `certs/localhost.pem` was NOT vendored;
  our host serves its own `cert/cert.pem` (CN=manuals.playstation.net).
