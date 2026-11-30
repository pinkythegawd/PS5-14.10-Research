Place zetaHEN payload ELFs here, e.g.:

  payload/zeta1410.elf     the 14.00/14.10 kernel-flags bring-up ELF
  payload/zetaHEN.elf      the full zetaHEN daemon

The console-side zetaHEN daemon pulls from:
  http://<host-ip>/payload/<name>.elf
  http://<host-ip>/zeta/queue.json     (optional queue: {"next": "<file>.elf"})
