/* Firmware offset table + Debug Settings enablement recipe for 14.00/14.10.
 *
 * The four-write sequence follows PS5-UMTX-Jailbreak (reference in README):
 *   security_flags, target_id(+0x09), qa_flags(+0x24), utoken_flags(+0x8C).
 * After the writes, the user must fully exit Settings and reopen it so
 * SblRcMgrIsAllowDebugMenuForSettings re-evaluates during menu-tree rebuild.
 */
#ifndef KERNEL_FLAGS_H
#define KERNEL_FLAGS_H

#include <stdint.h>

struct fw_offsets {
    unsigned int  fw_major_minor;   /* 0x1400 / 0x1410 */
    uint64_t      security_flags;   /* kernel .data address (base-resolved) */
    int           verified;         /* 1 = confirmed from kernel dump */
};

/* Verified/expected offsets. DATA_BASE is resolved at runtime by the KASLR
 * oracle (fault-code route, probes 1199a-c). 14.00 is marked unverified:
 * one kernel-dump calibration run settles it. */
extern const struct fw_offsets FW_TABLE[];
extern const int FW_TABLE_LEN;

/* KASLR oracle: kernel .data base, resolved per boot (0 until wired). */
uint64_t kaslr_data_base(void);

/* Report channel to the host page (shared with ../payload-elf). */
extern char g_report[8192];
void payload_report(void);

/* Kernel R/W primitives injected by the WebKit stage-3 chain. Implemented
 * there; this module only consumes them. */
int  kread(uint64_t addr, void *out, uint64_t len);
int  kwrite(uint64_t addr, const void *in, uint64_t len);

int  fw_detect(void);                     /* returns fw id or -1 */
int  kernel_flags_enable_debug(void);     /* the four writes, with verify */
#endif
