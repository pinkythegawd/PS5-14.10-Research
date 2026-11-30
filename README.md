# ZigZag — PS5 14.00 & 14.10 Jailbreak Research

**By the Ziggy PS5 Community on Discord and MikePinku** (aka `pinkythegawd` on GitHub).

Open research on the PlayStation 5 security stack at firmware **14.00/14.10**,
working the path **userland code execution → kernel read/write**, with a
WebKit userland chain that is live on retail consoles and a kernel-recon
engine that turns every boot into classified data.

> **Status:** the WebKit FontFace UAF chain lands routinely on retail
> 14.10 (arbitrary WebProcess R/W, RIP control, pivot-pass ROP). Kernel
> R/W is **not demonstrated yet** — the critical path is a verified
> 14.10 kernel dump or a private bug. Everything else in this README is
> measured, on-device, and reproducible.

<a href="https://discord.gg/xdUZ7RpgC4">
<img src="https://img.shields.io/badge/JIGGY-Discord-5865F2?style=for-the-badge&logo=discord&logoColor=white" alt="Join Discord" height="52"/>
</a>

---

## What is in this repo

| Piece | What it is |
|---|---|
| **The WebKit chain** (`ps5-1410-kit/host/www/galberik/`) | The FontFace UAF exploit: arbitrary WebProcess R/W, KASLR defeat, stage boot, pivot-pass ROP. Lands routinely (VERDICT) on retail 14.10. |
| **KRECON** (`src/poc/kernel_recon.js`) | A kernel-syscall readback engine riding the chain. Tier-1 sysctl sweep COMPLETE (72 nodes). Live reads: the 14.10 build string, HW machine/model/ncpu/pagesize, osrevision/boottime, and a live thread-priority readback. |
| **zetaHEN** (`ps5-1410-kit/zetaHEN/`) | A fork of etaHEN built for players: smoother (zero-wait Toolbox, payload hot-swap), more stable (daemon watchdog, crash-report channel, verified-or-refuse offsets), more functionality. GPLv3 inherited from etaHEN. |
| **The dump path** (`host/tools/`, `src/poc/kernel_dump.js`) | Armed end-to-end: the `/dump/chunk` host route, the assembler + verifier (`assemble_dump.py`, `verify_kernel_dump.py`) — waiting on the capability trigger. |
| **The run-card system** (`docs/CONSOLE-RUN-CARD.txt`) | Every console boot pre-registered, predicted, classified, and recorded. Machine-written verdict blocks. |

## The rules that made this work

- **Verified-or-refuse.** Never invent numbers; an unknown earns a boot.
  Unverified offsets (four-write `DATA_BASE+0xDA4064`, `ALLPROC+0x28D9EA0`)
  stay marked UNVERIFIED and are never touched.
- **One attempt per fresh boot.** Predictions before the boot; failures
  classified, never papered over; a spent boot = residue data.
- **The byte law.** Every `kernel_recon.js` rung = exactly 9,219 CRLF
  bytes; `payload.js` = 1,018. Rungs cost zero calibration (allocation-
  neutral slot swaps + the broken calibration wall — see
  `docs/CALIBRATION-MECHANISM.md`).
- **Cite file:line** for every claim about existing code.

## What has been accomplished (measured, on-device)

- **The calibration wall is broken.** The chain's spray calibration
  (got/want index drift) was reverse-engineered and defeated with
  allocation-neutral instrumentation: equal-count/equal-shape slot swaps,
  buffer reuse, zero new literals, and the byte law. Drift has never
  reappeared. See `docs/CALIBRATION-MECHANISM.md`.
- **Tier-1 sysctl sweep COMPLETE** (72/72 nodes, 8+ boots). The readable
  set = the text/u32 identity nodes + hw1/hw2/hw3/hw7 + the rtprio window.
  **Zero kernel pointers found** — the EPERM wall is proven comprehensive
  for every node tried.
- **The errno hook is wired and proven.** The thread errno cell address is
  read per process (six distinct values across six boots — a real
  libkernel-region pointer). The regime question (rax = −errno vs −1
  masked) is one boot from settled: the v6c rung reads the cell back via
  `strerror` per probe and classifies every grid line in-run
  (EPERM = sandbox-blocked, ENOSYS = absent, EINVAL = alive-and-reachable,
  EFAULT = pointer-form).
- **The live thread-priority readback is confirmed**: six distinct rtprio
  values across six boots (`03 00 XX 03`), constant within a webview's
  lifetime, varying per boot — a dynamic kernel-sourced datum.
- **The 16KB page size is kernel-readback-confirmed** (hw7 = `ok:sz4`,
  pagesize 0x4000).
- **The FW-translate regression is diagnosed**: the 0x300000000 sysctl
  name-translate returns −1 (the translate itself is the failing half;
  hypotheses (a)/(b) falsified offline). The build-string gate carries FW
  verification regardless: `r230171/releases/14.10 Sep 28 2026 02:18:33`.
- **A userland self-read lead** (WebKit side): the winner-view experiment
  leaks real heap addresses; its dash index is bimodal per boot state with
  a systematic drift (+8 in the dominant state) — a fixable constant.

## Where we are and what is next

- **v6c** is staged: single-beacon JSON report (the console dropped ~half
  of a ~25-beacon report under load — one beacon fixes attribution),
  strerror cell readback, per-slot sequence ids, failure-visible tags,
  the P0 capability matrix (socket AF_INET/AF_INET6, open /dev/random,
  open /, pipe, kqueue), and the AF=666 −errno discriminator.
- **Boot 8 is pre-staged in four variants**, selected by the outcome of
  the P0 boot: the P1 write-class ladder, the fd chain + ioctl sweep, the
  dlsym single-shot, or the grid re-probe with per-cell capture.
- **The critical path** is unchanged: a verified 14.10 kernel dump (the
  verification and assembly tooling is ready and waiting) or a private
  bug. The evidence package for the dump ask is complete.
- **The repo push** to the community mirror follows this publication.

Full details: [`ps5-1410-kit/SESSION-RESUME-FULL.txt`](ps5-1410-kit/SESSION-RESUME-FULL.txt),
[`ps5-1410-kit/RESEARCHER-HANDOFF.txt`](ps5-1410-kit/RESEARCHER-HANDOFF.txt),
[`docs/LEAK-SWEEP-MATRIX.md`](ps5-1410-kit/docs/LEAK-SWEEP-MATRIX.md),
[`docs/CONSOLE-RUN-CARD.txt`](ps5-1410-kit/docs/CONSOLE-RUN-CARD.txt).

## Disclaimer

Research only. Nothing here modifies your console; the data-collection
probes are read-only. Use on your own console, at your own risk. All
offsets are verified in-run before use; unverified ones are refused.
GPLv3 applies where inherited (zetaHEN / etaHEN).
