/* PS5 14.10 debug-settings payload - entry point.
 * Skeleton: the control flow and beacon/report hooks are final; the actual
 * patch offsets come from the 14.10 calibration dump (next milestone).
 * Built with ps5-payload-sdk (see README.md). */
#include "payload.h"

static void *memset(void *d, int c, unsigned long n) {
    unsigned char *p = d;
    while (n--) *p++ = (unsigned char)c;
    return d;
}

void _start(void) {
    memset(g_report, 0, sizeof(g_report));

    /* 1. enable the debug settings menu (patch table in debug_settings.c) */
    debug_settings_enable();

    /* 2. kernel dump, once the kernel R/W primitive is live */
    kernel_dump();

    /* 3. report back to the host page over the established channel */
    payload_report();
    for (;;) {
        /* stay resident until the console reboots the WebProcess */
        sceKernelSleep(1);
    }
}
