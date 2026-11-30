# LEAK-SWEEP-MATRIX — 14.10 kernel pointer leak grid

*Mission Track A. Goal: find a call that writes a kernel VA into a user
buffer we control. Discipline: one probe per beacon (`LEAK-PROBE`), raw
buffers stay in the stage heap, CONFIRMED only after two independent probes
agree AND a read at that VA returns the expected sentinel (needs a kernel
read primitive — until then candidates are CONFIRMED-CANDIDATE).*

## Status legend

- `RUN` = executed on console this iteration
- `ARMED` = in the batch, executes on the next console run
- `BLOCKED` = cannot run yet, with the reason
- `PENDING` = planned, not yet wired

## Tier 1 — direct VA exposure

| id | probe | syscall no. source | status | result |
|---|---|---|---|---|
| A1a | `kldstat(-1, &stat{name:"kernel"})` — name-lookup form avoids the dynamic-id dependency; `stat.address` @ +0x410 = kernel load VA | FreeBSD amd64 148 (0x94); number is standard BSD, args validated | **ARMED** | — |
| A1b | `kldnext(0)` — first module id | FreeBSD amd64 146 (0x92) | **ARMED** | — |
| A1c | `kldfirstmod(id)` — needs the id from A1b at exec time = dynamic arg | 147 | **BLOCKED** (static ROP chain cannot thread a runtime value; two-pass alternative needs in-boot state, see run card note) |
| A2 | `sceKernelVirtualQuery` with kernel-range hint | PS5-specific number = **unknown** (not in chain's SYSCALL table, src/core.js:93-172) | **BLOCKED** (no-invent rule; add once the number is confirmed from the SDK headers offline) |
| A3a | sysctl mib taxonomy `{6,k}` k=0..30 (CTL_HW) | sysctl = 0xca (chain table) | **EXECUTED (Boot 4, 22:44)** | partial grid: hw7 = ok:sz4 = HW_PAGESIZE (16KB pages confirmed via kernel readback); rest EPERM; hw0-3/24-30 dropped by the beacon ring |
| A3b | sysctl mib taxonomy `{4,k}` k=0..40 (CTL_NET) | same | **EXECUTED (Boot 4, 22:44)** | net13-40 = uniform EPERM; net0-12 dropped by the beacon ring; no readable node |
| A3c | sysctl `{1,k}` k=25..96 remainder | same | **PENDING** (budget: next batch) |

## ERRNO INTERPRETATION RULE (brief 3 G3 — binding for every grid entry)

History: through Boot 5 every grid "errno" = |ret| of the probe's rax — the
report reads the return value, not the thread errno cell. Two regimes are
possible: the kernel/wrapper returns **-errno in rax** (then |ret| = the TRUE
errno and every "EPERM" = real), or it returns **-1 with the errno in the
thread cell** (then |ret| = meaningless). The v6a discriminator settles it:
`sysctl([99,99])` — a nonexistent node — must return ENOENT=2 if rax=-errno,
or -1 if masked. A direct call slot to `native_context.targets.errno_fn`
(lk_errno, boot.js:221) returns the thread errno cell ADDRESS, wiring-proofed
and banked.

Binding interpretation (applies the moment the discriminator resolves):
- EPERM(1)   = present-but-permission-blocked (sandbox wall)
- ENOSYS(78) = absent trampoline slot — unimplemented, not blocked
- EINVAL(22) = shape/arg rejected — the call REACHED real code; the node is
               ALIVE and reachable (the 674 magic-gate class, see
               docs/VIRTUAL_QUERY_ALL_674_14_10.md)
- EFAULT(14) = pointer rejected — also reachable; check pointer form first
If the grid resolves mostly ENOSYS, the "sandbox story" in this matrix is
rewritten and the retry plan switches to symbol resolution, not permission
hunting. If mostly EPERM, the wall = the sandbox and stands.

## Tier 2 — kernel-populated structs (pointer-shaped qword scan)

| id | probe | status | result |
|---|---|---|---|
| A5 | umtx_op UMTX_OP_SHM + fstat | **BLOCKED** — UMTX_OP_SHM op number + fd-return semantics not confirmed offline; no-invent rule |
| A6 | `cpuset_getaffinity(3,1,-1,0x100,&mask)` | **ARMED** — number 0x1e7 in chain table (src/core.js) |
| A7 | aio_read/aio_error/aio_return | **BLOCKED** — aio syscall numbers unconfirmed offline |
| A8 | mq_open/mq_getattr, sem_getvalue | **BLOCKED** — numbers unconfirmed |
| A9 | extattr_list_file/extattr_get_file | **BLOCKED** — numbers unconfirmed |
| A10 | acl_get_file | **BLOCKED** — number unconfirmed |
| A11 | getfsstat/statfs | **BLOCKED** — number candidate 189/190 not verified offline; no-invent rule |
| A12 | recvmsg SCM_RIGHTS/BINTIME, LOCAL_PEERCRED | **BLOCKED** — recvmsg = 0x1d in table but needs a connected fd created earlier in the same chain (socketpair → fd = dynamic arg). Needs the two-pass design. |
| A13 | sigtimedwait/wait6 siginfo_t | **BLOCKED** — numbers unconfirmed |
| A14 | `rtprio_thread(0=RTP_LOOKUP, 0, &rtprio)` | **ARMED** — 0x1d2 in table |
| A15 | full 0x160 module-info struct sparse scan (libkernel handle 0x2001 = static) | **PENDING** — GetModuleListInternal fn pointer = dlsym-resolved at runtime = dynamic call address; needs the batch to thread a runtime-resolved pointer (same two-pass family as A12) |

## Tier 3 — write/overflow candidates (only after Tier 1/2 logged)

| id | probe | status |
|---|---|---|
| A16 | setsockopt IPV6_2292PKTOPTIONS cmsg_len overflow (ip6_setpktopt class) | **PENDING** — wired after the errno grid is in |
| A17 | IP_OPTIONS/IPV6_RTHDR/HOPOPTS/DSTOPTS length mismatch + getsockopt echo diff | **PENDING** |
| A18 | sendmsg msg_controllen vs cmsg_len mismatch | **PENDING** |
| A19 | sysctl oldlenp TOCTOU (two threads, PROT_NONE fault page) | **PENDING** — needs a second thread; thr_new (0x1c7) is in table |
| A20 | sceKernelBatchMap count/length mismatch | **BLOCKED** — PS5 syscall number unconfirmed |

## Blocked-family root cause (one cause, one fix)

Five BLOCKED rows share the same constraint: **the pivot-pass ROP chain takes
only build-time constants** (args and call addresses). Any probe needing a
runtime-resolved value (module fn pointers, fd numbers, kld ids) needs the
two-pass design: pass 1 resolves and beacons the value; the host writes it
into `/zeta/base.json`-style sidecar files; pass 2 (same boot, Guide reopened)
fetches it at script-load time and threads it as a constant. Nothing carries
across boots (R3) — the sidecar is scoped to the boot that produced it.

## Track B — dump pipeline (built and armed this iteration)

- Host: `/dump/chunk` route in the patched autoloader host (autoloader_host.py,
  `_dump_chunk`) — sha256-verifies each chunk, writes
  `captures/dumpchunks/<base>_seqNNNNN.bin` + `_manifest.jsonl`.
- Assembler: `host/tools/assemble_dump.py` — sequence/continuity check, per-
  chunk sha256, emits `dumps/k1410_live.elf` + manifest, then the law:
  `verify_kernel_dump.py dumps/k1410_live.elf --fw 14.10`.
- Chain: `src/poc/kernel_dump.js` — armed STANDBY. Fires only with BOTH
  (1) confirmed base (host serves `/zeta/base.json` from the same boot's
  LEAK verdict) and (2) `window.KDUMP_READ` (a kernel read primitive — none
  exists yet; the file beacons DUMP-STANDBY per run). Injection = payload.js
  poc_run (healthy window), NOT a wrapper (clobber rule).
- Build-string self-check is implemented in-chunk (exactly-one-hit rule).

## Deviations from brief (honest)

- `buf_sha` on LEAK-PROBE beacons = fletcher-32 checksum (`buf_cksum`), not
  sha256 — a console-side sha256 is not worth the post-verdict budget since
  the host verifies sha256 on the exfil path itself.
- bss chunks are emitted as zero-filled with a `bss:1` flag on the chunk
  record (brief §5.3 honored via the manifest flag).
