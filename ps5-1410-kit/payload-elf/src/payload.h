/* Shared declarations for the 14.10 debug-settings payload (skeleton). */
#ifndef PAYLOAD_H
#define PAYLOAD_H

#include <stdint.h>

struct patch_entry {
    uint64_t vaddr;      /* absolute or base-relative address, per kind */
    uint8_t  patch[16];  /* replacement bytes */
    uint8_t  verify[16]; /* expected original bytes (sanity check) */
    uint8_t  len;
    uint8_t  kind;       /* 0 = text, 1 = data, 2 = sdata */
    const char *name;
};

extern char g_report[8192];

void debug_settings_enable(void);
int  kernel_dump(void);
void payload_report(void);
void sceKernelSleep(int s);

#endif /* PAYLOAD_H */
