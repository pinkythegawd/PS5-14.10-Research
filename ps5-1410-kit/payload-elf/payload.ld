/* Payload linker script (ps5-payload-sdk flavor).
 * Adjust to the SDK's payload.ld; kept local so the kit is self-contained. */
OUTPUT_FORMAT("elf64-x86-64")
OUTPUT_ARCH(i386:x86-64)
ENTRY(_start)

PHDRS {
  text   PT_LOAD FLAGS(5);
  data   PT_LOAD FLAGS(6);
  dynamic PT_DYNAMIC FLAGS(6);
}

SECTIONS {
  . = 0x100000;
  .text   : { *(.text .text.*) }              :text
  .rodata : { *(.rodata .rodata.*) }          :text
  .data   : { *(.data .data.* .bss .bss.* COMMON) } :data
  .dynamic : { *(.dynamic) }                  :data :dynamic
  .dynsym : { *(.dynsym .dynstr .gnu.hash) }  :data
  /DISCARD/ : { *(.eh_frame .note*) }
}
