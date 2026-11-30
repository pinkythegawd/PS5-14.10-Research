# zetaHEN 14.00 / 14.10 layer

Standalone build of the zetaHEN kernel-flags layer for firmware 14.00/14.10 —
a minimal ps5-payload-sdk ELF used for **early bring-up and testing** of the
Debug Settings enablement before/alongside the full daemon fork in
`../source/`.

Same code as `../source/daemon/source/zetahen_kernel_flags.c`, standalone:

```
make        # -> etahen1410.elf (rename target: zeta1410.elf)
```

Firmware offset table (verify from `payload-elf`'s `kernel_dump()`):

| FW | `security_flags` raw .data offset | verified |
|---|---|---|
| 14.00 | `0x0D9C000` (placeholder) | NO — refused at runtime |
| 14.10 | `0x0DA4064` | pending independent dump check |

Runtime policy: any unverified offset is **refused** (`-2`), never guessed.
