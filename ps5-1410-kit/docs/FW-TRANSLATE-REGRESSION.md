# FW-TRANSLATE-REGRESSION.md — the `kern.sdk_version` translate regression

Brief 3 §4 side track. Written at Gate Zero; hypotheses (a)/(b) falsified
offline, (c) live for the next boot. One rung slot spent: the translate's
return is now visible (v6a: skip -> val).

## The phenomenon

Session 1 (KRECON v4/v5, boots ~20:00): the two-call chain —

1. `sysctl(0x300000000, 2, fw_mib, fw_xlen, name_buf, name_len)` — the
   magic-pointer translate that resolves `kern.sdk_version` into a 2-word MIB
   (src/poc/kernel_recon.js, the fw block; byte-identical since v2)
2. `sysctl(fw_mib, 2, fw_buf, fw_len, 0, 0)` — the read

worked: `fw=14.10` reported in 4 boots.

Tonight (5 boots, 22:30-22:49): the read reports `fw=errno=1(EPERM)` in all
five. The read's EPERM = consistent with a failed translate leaving the mib
zeroed (reading [0,0] = denied). The translate itself = a skip meta — its
return was never beaconed in any session. That ends tonight: v6a makes it a
val meta.

## Hypotheses (brief 3 §4, cheapest first) — outcomes

(a) **The SIGSYS guard changed errno propagation inside the translate
wrapper.** FALSIFIED structurally: the guard rides the L0 slots near the END
of the batch (kernel_recon.js: the sigaction block sits after the
procall/kinfo0 reads, ~slot 102 of 107), while the translate = ~slot 5. In
every boot the translate executed BEFORE the guard was installed — the guard
cannot have touched its return path. The regression also predates nothing:
it appeared the same night the guard was introduced, but positionally
independent. Cited: the boot ledger (CONSOLE-RUN-CARD.txt Boots 1-5).

(b) **The translate needs a pre-spray sanitizer registration that session 1
did and later rungs dropped.** FALSIFIED offline: `git log -S '0x300000000'`
shows the fw block introduced in c3f5ff61 (v2) and byte-identical through
0215b35b (v3) to tonight's v5 — nothing around it changed between the
working session-1 boots and the failing tonight boots. The grep for a
dropped registration finds no commit touching the fw block other than the
meta-kind change (v6a).

(c) **The 0x3 pointer is formulaic from the user VA.** LEADING, LIVE. The
session-1 data point is thin: `0x300000000` is a fixed constant that
happened to work then; if the kernel-side magic dereferences a
kernel/user boundary that moved (the stage/heap base is boot-dependent:
0x10002c4000-class addresses tonight vs session 1), the same constant may
no longer hit the sanctioned window. The 674 precedent
(docs/VIRTUAL_QUERY_ALL_674_14_10.md) shows Sony syscalls gated on magic
dwords that must match exactly — a fixed magic that is actually
layout-derived would behave exactly like this: work for a while, then fail
silently with -1/EPERM once the layout shifts. TEST: v6a beacons the
translate's ret; if it is -1, next iteration derives the formula from the
session-1 captures and tests a 0x3-form read on one hw node.

## MEASURED (Boot 6-REDO, 23:14, run 357)

The translate's ret = visible and = **-1**. The translate itself is the
failing half; the read never gets a valid mib. Hypothesis (c) is
strengthened: the fixed 0x300000000 magic no longer hits whatever the
kernel-side path expects (layout-dependent per the 674 precedent), OR the
translate path is sandbox-gated in a way session 1's boots did not hit.
Next probe (one slot): the translate with the name in the OLD position and
the magic in the NEW position, or the derived-formula test if a session-1
capture of the resolved mib turns up. Until then the fw datum = cosmetic:
the build-string gate (version/osrelease reads) carries the FW
verification without the translate.

## What v6a changes

- The translate's meta: skip -> val, name:''. Its return lands in the
  report as the first name-less val line. Prediction for Boot 6: -1 (the
  translate itself failing) vs a pointer/mib-word value (the translate ok
  and the READ the failing half — which would point at a different layer).
- If the translate = ok and the read = EPERM, the mib = valid and
  kern.sdk_version = permission-blocked = a NEW sysctl datum.

## Budget note

Zero dedicated boots: the test rides v6a (Boot 6). The formula derivation
(hypothesis c) = console-free offline work against the session-1 captures
if the ret datum demands it.
