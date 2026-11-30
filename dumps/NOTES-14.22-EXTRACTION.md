# 14.22 Kernel + Hypervisor Dump — Extraction Notes

*Source: KIMUNAKI dumps, received 2026-11-23. Both fully decrypted, plaintext x86-64.*

## Files

| file | what | VA base | size |
|---|---|---|---|
| `KIMUNAKI_PS5_kernel_1422.elf` | PS5 kernel, ET_EXEC, 3 LOAD segs | — | 47.6 MB |
| `k1422_text_rx.bin` | kernel text (RX) | `0xffffffff80210000` | 13.5 MB |
| `k1422_rodata.bin` | kernel rodata (RO) | `0xffffffff80ef0000` | 14.3 MB |
| `k1422_data_rw.bin` | kernel data + bss | `0xffffffff81c95000` | 19.7 MB (filesz 0x12dcc28) |
| `KIMUNAKI_hypervisor_14.22.elf` | hypervisor blob, 1 RWX seg @ VA 0 | — | 475 KB |
| `hv1422.bin` | hypervisor payload | VA 0 (relocatable) | 471 KB |

## Identification

* Kernel entry `0xffffffff8045a6c0` → file `0x25a6c0`: `mov word [0x472], 0x1234`
  — classic FreeBSD boot flag store. Legit code.
* Build strings (data seg, VA `0xffffffff81cc4391` region):
  * `r230580/releases/14.22 Oct 27 2026 02:17:44`
  * `ORBISYS Fri Mar 12 11:38:36+0900 2021` (FreeBSD base build tag)
  * `0.0-prototype`
* Sony strings present (`Sony`, `PS5_APP`, HMDDFU debug strings).
* **No symbol table** — retail-stripped: no `\x00memcpy\x00`/`sys_open` strings,
  no Elf64_Sym runs anywhere. Reversing is pattern/strings-based only.
* The block at file `0xcf2000` (rodata) is a pointer array, not a symtab.

## Hypervisor blob

Plaintext code (0xCC-padded, MSVC-style prologues), custom section names:
`.init_bsp`, `.init_ap`, `.s3_persistent_data`, `.ro_stack_chk_guard`,
`.region_start_ptr`. Source paths reveal the tree:
`J:/src/sys/main.cpp`, `J:/src/sys/page_pool.cpp`, `J:/src/gameos/gameos.cpp`,
`J:/src/gameos/msr.cpp`.

## Relation to the 14.00/14.10 target

* 14.22 = adjacent firmware; use as structural reference only. The staged
  14.10 four-write location (`DATA_BASE + 0x0DA4064`) lands on **zeros** in
  14.22 — offsets do NOT carry over.
* Value: once a 14.00 or 14.10 dump arrives, cross-version diffing (same build
  tag scheme, same segment layout style) makes offset derivation tractable.
* Kernel data base for 14.22: `0xffffffff81c95000` (LOAD3 RW).

## TODO

- [ ] Obtain 14.00/14.10 kernel dump for direct offset verification
- [ ] Cross-diff 14.22 vs target FW for the four-write flag and debug settings
- [ ] Extract hypervisor `.init_bsp` entry chain for loader research
