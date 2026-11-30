#include "kernel_flags.h"

const struct fw_offsets FW_TABLE[] = {
    { 0x1400, 0x0D9C000, 0 },    /* 14.00: raw .data offset TBD - between 13.60's
                                    0x0D79064 and 14.10's 0x0DA4064; one kernel
                                    dump settles it. Placeholder 0x0D9C000 marked
                                    unverified. */
    { 0x1410, 0x0DA4064, 0 },    /* 14.10: ps5-payload-dev/sdk (Agent 2); verify
                                    independently from the kernel dump */
};
const int FW_TABLE_LEN = sizeof(FW_TABLE) / sizeof(FW_TABLE[0]);

uint64_t kaslr_data_base(void) {
    /* Fault-code oracle route (probes 1199a-c): the WebKit stage-3 chain
     * resolves the kernel slide per boot and hands it to this payload.
     * Returns 0 until that wiring exists. */
    return 0;
}

/* target_id byte: retail CEX boots 0x83. TestKit/DEX identity (0x82) makes
 * SblRcMgrIsAllowDebugMenuForSettings pass by identity alone. */
#define TARGET_ID_CEX     0x83
#define TARGET_ID_TESTKIT 0x82

static const struct fw_offsets *current = 0;

int fw_detect(void) {
    /* sceKernelGetFirmwareVersion-equivalent; the payload SDK exposes it.
     * Stub returns 14.10 until linked against the SDK build. */
    current = &FW_TABLE[1];
    /* resolve base-relative offset -> absolute address at runtime */
    uint64_t base = kaslr_data_base();
    if (base == 0) return current->fw_major_minor;   /* report fw; writes no-op */
    struct fw_offsets *row = (struct fw_offsets *)&FW_TABLE[current - FW_TABLE];
    /* const table is patched via the R/W primitive's own storage in the
     * real build; the scaffold records the resolved base in g_report. */
    (void)row;
    return current->fw_major_minor;
}

int kernel_flags_enable_debug(void) {
    if (!current || !current->security_flags) return -1;   /* offsets unresolved */
    uint64_t base = current->security_flags;

    uint32_t security_flags_val = 0;         /* exact value: from kernel dump */
    uint8_t  target_id          = TARGET_ID_TESTKIT;
    uint32_t qa_flags_val       = 0;         /* debug-menu bits: from kernel dump */
    uint8_t  utoken_flags_val   = 0;         /* utoken bits: from kernel dump */

    if (kwrite(base + 0x00, &security_flags_val, 4) != 0) return -2;
    if (kwrite(base + 0x09, &target_id, 1)          != 0) return -3;
    if (kwrite(base + 0x24, &qa_flags_val, 4)       != 0) return -4;
    if (kwrite(base + 0x8C, &utoken_flags_val, 1)   != 0) return -5;

    /* verify pass: read back all four and compare */
    uint32_t v32; uint8_t v8;
    if (kread(base + 0x00, &v32, 4) != 0 || v32 != security_flags_val) return -6;
    if (kread(base + 0x09, &v8, 1)  != 0 || v8  != target_id)          return -7;
    if (kread(base + 0x24, &v32, 4) != 0 || v32 != qa_flags_val)       return -8;
    if (kread(base + 0x8C, &v8, 1)  != 0 || v8  != utoken_flags_val)   return -9;

    /* Menu entry appears the next time Settings is opened after a full exit. */
    return 0;
}
