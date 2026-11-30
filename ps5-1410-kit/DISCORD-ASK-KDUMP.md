# Ask: 14.00/14.10 kernel dump (Ziggy PS5 Community)

**tl;dr — if anyone with kernel access on 14.00–14.22 can run a kernel dump
(KIMUNAKI, kdump_ps5, or equivalent) on a 14.00 or 14.10 console, the ZigZag
kit is ready to turn it into verified offsets for everyone within hours.**

## What we already have (verified live on a retail 14.10 console)

* Full WebKit userland chain, on-device, stable: verdict beacons across
  repeated boots (arbitrary WebProcess R/W, module bases, CFI-valid native
  calls, ROP past the syscalls gate).
* **Kernel build string read from kernel memory with zero kernel R/W**
  (live sysctl read, reproducible across boots):

  ```
  r230171/releases/14.10 Sep 28 2026 02:18:33
  ```

  (14.22 reference: `r230580/releases/14.22 Oct 27 2026 02:17:44` — same
  scheme, different revision/date. Both `0.0-prototype` osrelease.)
* Complete errno map of the retail 14.10 sysctl wall: exactly 8 readable
  kern nodes (ostype/osrelease/osrevision/version/{1,10}/{1,20}/{1,21}/{1,24}),
  KERN_PROC locked except node 8 = caller's own proc record (6,576 B, fully
  decoded: name, labels, counters, **no kernel pointers**).
* Depth-1 sysctl = uniformly EPERM; /dev/klog|kmem|mem = EPERM on open.
  Conclusion: the browser path cannot shortcut the kernel base — we know,
  we tried everything the surface offers.

## What we need

A kernel image from **14.00 or 14.10** (either firmware works; 14.00 = safer
bet for anyone with a second console). Whole-image ELF like KIMUNAKI's 14.22
file, or the three segment bins — both fine.

## What we promise

1. **Verification first**: the dump gets checked against the build string
   above before anything touches our tables (verifier tool already written
   and exercised on the 14.22 reference).
2. **Offset derivation**: cross-diff against the 14.22 reference dump and the
   13.60 live dump for the four-write flag (SECURITY_FLAGS), ALLPROC,
   TARGETID/QA/UTOKEN locations — the SDK's shared 14.x block currently
   fails verification on 14.22 (flag location = all zeros), so it needs a
   real 14.10 pass either way.
3. **Publish**: verified offsets go back to the community with the derivation
   notes, same as our other docs.

Privacy: the dump itself stays local; only the derived offsets + verification
notes get published.

*ZigZag — Ziggy PS5 Community & MikePinku (pinkythegawd).*
