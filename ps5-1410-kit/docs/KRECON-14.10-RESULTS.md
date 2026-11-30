# KRECON — Retail 14.10 Syscall-Surface Recon (live console)

*Executed 2026-11-29 20:06 EST, PS5 retail 14.10, WebKit chain (Galberik fork),
pid 115, verdict delivered before recon ran. All probes read-only, batched
into the pivot-pass ROP chain, results read back post-verdict from stage
memory. Zero kernel R/W used anywhere — every line below is kernel testimony
through the syscall interface alone.*

## Headline: the kernel build string, read from kernel memory

```
version = r230171/releases/14.10 Sep 28 2026 02:18:33
```

This satisfies the project's dump-verification law for any 14.10 kernel dump
offer: a real 14.10 kernel image must carry this exact build string. (The
14.22 reference dump reads `r230580/releases/14.22 Oct 27 2026 02:17:44` —
different revision, different date, consistent chain of custody.)

Also from kernel memory:
```
ostype     = FreeBSD
osrelease  = 0.0-prototype
osrevision = 199506
boottime   = 58c10c6b 00000000 71650a00 00000000
```

## Process identity (retail webprocess, as designed)

| Field | Value | Meaning |
|---|---|---|
| pid | 115 | verdict-consistent |
| uid | 0x1 | non-root |
| sandbox | 0x1 | sandboxed |
| fw (kern.sdk_version) | EPERM | the SDK sysctl is locked on retail |

## The permitted sysctl surface (CTL_KERN depth-2)

Readable nodes and sizes (everything else returned EPERM):

| MIB | size | note |
|---|---|---|
| kern.ostype {1,1} | 8 | string ✓ read back |
| kern.osrelease {1,2} | 14 | string ✓ "0.0-prototype" |
| kern.osrevision {1,3} | 4 | int ✓ 199506 |
| kern.version {1,4} | 44 | string ✓ **build string above** |
| {1,10} | 1 | value pending v4 read |
| {1,20} | 4 | value pending v4 read |
| {1,21} | 16 | struct ✓ boottime |
| {1,24} | 4 | value pending v4 read |

Depth-1 probes ({top} alone) = uniformly EPERM: the policy wall sits on the
top-level lookup, while the depth-2 kern tree is selectively open.

## KERN_PROC map ({1,14,x,0}, pid 0 = swapper)

**Every subnode = EPERM except x=8: `ok:sz6576`.** KERN_PROC_ALL (x=0) = EPERM.
Node 8 = the only permitted kernel proc-structure read on retail — v4 reads
its 6576 bytes (swapper) as the raw struct reference.

## Device nodes

`/dev/klog`, `/dev/kmem`, `/dev/mem` — all EPERM on open (never read).

## What this means for the kernel R/W path

1. **FW verification is now possible end-to-end from a browser-only console**:
   any claimed 14.10 kernel dump must match `r230171/releases/14.10 Sep 28
   2026 02:18:33` before its offsets touch `FW_TABLE`.
2. The sysctl wall = errno-mapped and complete: no kernel-memory read node
   beyond the 8 listed. The proc8 exception is the follow-up thread.
3. The three Ziggy kernel reads (image base, DATA_BASE+0xDA3E0, ALLPROC)
   remain ARMED — they need the kernel R/W primitive (four-write → primitive),
   which needs a live-verified offset set, which the build string now gates.

*ZigZag — Ziggy PS5 Community & MikePinku (pinkythegawd).*
