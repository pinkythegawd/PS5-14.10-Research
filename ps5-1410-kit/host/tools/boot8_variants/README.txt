BOOT 8 VARIANT STAGING (brief 4 deliverable 4)
==============================================
The Boot 7-REDO rung = v6c. Boot 8 = the LAST boot; its rung = selected by
the O-branch that beacons_to_runcard.py writes into the run card. Each
variant = a patch script over the v6c file: it swaps the kern10 block (the
alive-map = banked across 8 boots, zero marginal info) for the variant's
slots, re-pads to EXACTLY 9,219 CRLF, recomputes the self-consistent KRECON
sha (sha256 of the file with the const zeroed), node --check's the result,
and runs the Gate Zero dry run. Nothing syncs until you choose.

USING A VARIANT AT HARVEST
  1. Read the MACHINE VERDICT BLOCK in docs/CONSOLE-RUN-CARD.txt ->
     the BRANCH SELECTED line (O1/O2/O3/O4).
  2. If the variant has FD placeholders (O1/O2): read the real fd numbers
     from the v6c report (the sock4/sock6/rnd/root rets and the pipewin
     window) and edit the two const FD lines at the top of the patch script.
  3. node host/tools/boot8_variants/oN_<name>.js
     -> writes src/poc/kernel_recon.js in place, asserts 9,219 CRLF,
     node --check clean, dry run clean, prints the new sha.
  4. cp to host/autoloader/overrides/src/poc/kernel_recon.js and update
     preregistered_sha.json with the printed sha (the run card's
     pre-registration block too).
  5. FULL POWER CYCLE. ONE attempt. wc -c both before the boot.

RULES THAT STILL APPLY
  - The batch stays <= 107 (each variant asserts it).
  - payload.js stays 1,018 bytes byte-identical.
  - The four-write / DATA_BASE+0xDA4064 / ALLPROC+0x28D9EA0 = UNTOUCHED.
  - No 14.22 offsets anywhere.
