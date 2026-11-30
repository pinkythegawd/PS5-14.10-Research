/* etaHEN-14.10 payload entry point. */
#include "kernel_flags.h"

static void *memset(void *d, int c, unsigned long n) {
    unsigned char *p = d;
    while (n--) *p++ = (unsigned char)c;
    return d;
}

void _start(void) {
    memset(g_report, 0, 4096);

    int fw = fw_detect();
    if (fw != 0x1400 && fw != 0x1410) {
        payload_report();   /* unsupported firmware: report and hold */
        for (;;) { }
    }

    /* Native route: four kernel .data writes (recipe in kernel_flags.c). */
    int rc = kernel_flags_enable_debug();

    /* etaHEN route: ShellUI Toolbox injection (skeleton). */
    if (rc == 0) {
        toolbox_inject_shellui();
    }

    payload_report();
    for (;;) { }   /* resident until reboot */
}
