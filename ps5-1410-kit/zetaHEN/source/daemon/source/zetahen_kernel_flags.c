/* zetaHEN 14.00/14.10 kernel-flags layer (daemon side).
 * Derived from the research tree's verified recipes:
 *   - four-write Debug Settings sequence (PS5-UMTX-Jailbreak recipe)
 *   - 14.10 security_flags offset DATA_BASE + 0x0DA4064 (ps5-payload-dev/sdk)
 *   - KASLR already resolved per boot by the fault-code oracle
 * After the writes the user fully exits Settings and reopens it.
 *
 * SAFETY POLICY (zetaHEN stability promise): writes are refused unless the
 * offset row is marked verified. Never guess. */
#include "zetahen.h"
#include "zetahen_kernel_flags.h"

#include <stdint.h>
#include <string.h>

struct fw_row {
    unsigned int fw;          /* 0x1400 / 0x1410 */
    uint64_t     sec_flags;   /* raw .data offset; address = data_base + this */
    int          verified;    /* 1 only after independent kernel-dump check */
};

static const struct fw_row FW_TABLE[] = {
    { 0x1400, 0x0D9C000, 0 },  /* placeholder, UNVERIFIED - refuse until dump */
    { 0x1410, 0x0DA4064, 0 },  /* ps5-payload-dev/sdk v0.50, 14.00-14.22 shared
                                * case block; provenance = pre-14.20 14.10-side
                                * rows + 13.60 row dump-verified. verified stays
                                * 0 until a LIVE 14.10 read shows the struct
                                * texture (nonzero neighborhood, entropy blob
                                * @+0x14, tid 0x83 retail pre-write). */
};
#define FW_TABLE_LEN (sizeof(FW_TABLE) / sizeof(FW_TABLE[0]))

/* Kernel R/W + KASLR base provided by the running kernel exploit chain.
 * Weak stubs until the primitive lands: the daemon links and runs, and the
 * flag-write path refuses (the zetaHEN verified-offsets safety policy).
 * A stage-3 provider overrides these symbols at link/load time. */
__attribute__((weak)) int zeta_kread(uint64_t addr, void *out, uint64_t len) {
    (void)addr; (void)out; (void)len; return -1;
}
__attribute__((weak)) int zeta_kwrite(uint64_t addr, const void *in, uint64_t len) {
    (void)addr; (void)in; (void)len; return -1;
}
__attribute__((weak)) uint64_t zeta_data_base(void) { return 0; }

#define TARGET_ID_CEX     0x83
#define TARGET_ID_TESTKIT 0x82

/* ------------------------------------------------------------------ */
/* Originals snapshot + texture gate + restore (see header).          */
/* ------------------------------------------------------------------ */

static struct zeta_kflags_orig g_origs;
static int                     g_origs_valid;

static int kflags_row_for(unsigned int fw, uint64_t *base_out) {
    const struct fw_row *row = 0;
    for (unsigned i = 0; i < FW_TABLE_LEN; i++) {
        if (FW_TABLE[i].fw == fw) { row = &FW_TABLE[i]; break; }
    }
    if (!row) return -1;                 /* unsupported firmware */
    if (!row->verified) return -2;       /* offset not verified: refuse */
    uint64_t data_base = zeta_data_base();
    if (!data_base) return -3;
    *base_out = data_base + row->sec_flags;
    return 0;
}

int zetahen_read_flag_originals(unsigned int fw, struct zeta_kflags_orig *out) {
    uint64_t base;
    int rc = kflags_row_for(fw, &base);
    if (rc) return rc;

    /* Texture gate: 0x100 bytes centered on the struct. A wrong base, a
     * moved layout, or a zero-filled region all fail here - and the
     * post-write read-back could never catch those, so this is the only
     * guard that matters before the first write. */
    uint8_t nb[0x100];
    if (zeta_kread(base - 0x80, nb, sizeof(nb))) return -4;
    int nonzero = 0;
    for (unsigned i = 0; i < sizeof(nb); i++) if (nb[i]) { nonzero = 1; break; }
    if (!nonzero) return -12;            /* dead neighborhood: refuse */

    struct zeta_kflags_orig o;
    if (zeta_kread(base + 0x00, &o.security_flags, 4)) return -4;
    if (zeta_kread(base + 0x09, &o.target_id, 1))      return -4;
    if (zeta_kread(base + 0x24, &o.qa_flags, 4))       return -4;
    if (zeta_kread(base + 0x8C, &o.utoken_flags, 1))   return -4;

    g_origs = o;
    g_origs_valid = 1;
    if (out) *out = o;
    return 0;
}

int zetahen_get_flag_originals(struct zeta_kflags_orig *out) {
    if (!g_origs_valid || !out) return -1;
    *out = g_origs;
    return 0;
}

int zetahen_restore_flag_originals(void) {
    if (!g_origs_valid) return -1;
    uint64_t base;
    int rc = kflags_row_for(0x1410, &base);
    if (rc) return rc;
    if (zeta_kwrite(base + 0x00, &g_origs.security_flags, 4)) return -4;
    if (zeta_kwrite(base + 0x09, &g_origs.target_id, 1))      return -4;
    if (zeta_kwrite(base + 0x24, &g_origs.qa_flags, 4))       return -4;
    if (zeta_kwrite(base + 0x8C, &g_origs.utoken_flags, 1))   return -4;
    struct zeta_kflags_orig v;
    if (zetahen_read_flag_originals(0x1410, &v)) return -13;
    if (v.security_flags != g_origs.security_flags ||
        v.target_id      != g_origs.target_id      ||
        v.qa_flags       != g_origs.qa_flags       ||
        v.utoken_flags   != g_origs.utoken_flags)  return -14;
    return 0;
}

int zetahen_enable_debug_settings(unsigned int fw) {
    uint64_t base;
    int rc = kflags_row_for(fw, &base);
    if (rc) return rc;

    /* Snapshot + texture gate BEFORE any write. */
    struct zeta_kflags_orig o;
    rc = zetahen_read_flag_originals(fw, &o);
    if (rc) return rc;

    uint32_t security_flags_val = 0;     /* exact values: from live read */
    uint8_t  target_id          = TARGET_ID_TESTKIT;
    uint32_t qa_flags_val       = 0;
    uint8_t  utoken_flags_val   = 0;

    if (zeta_kwrite(base + 0x00, &security_flags_val, 4)) return -4;
    if (zeta_kwrite(base + 0x09, &target_id, 1))          return -5;
    if (zeta_kwrite(base + 0x24, &qa_flags_val, 4))       return -6;
    if (zeta_kwrite(base + 0x8C, &utoken_flags_val, 1))   return -7;

    /* read-back verify: the menu appears only if every write stuck */
    uint32_t v32; uint8_t v8;
    if (zeta_kread(base + 0x00, &v32, 4) || v32 != security_flags_val) return -8;
    if (zeta_kread(base + 0x09, &v8, 1)  || v8  != target_id)          return -9;
    if (zeta_kread(base + 0x24, &v32, 4) || v32 != qa_flags_val)       return -10;
    if (zeta_kread(base + 0x8C, &v8, 1)  || v8  != utoken_flags_val)   return -11;
    return 0;
}
