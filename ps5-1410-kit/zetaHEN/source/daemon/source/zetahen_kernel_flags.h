/* zetaHEN daemon-side 14.00/14.10 layer declarations. */
#ifndef ZETAHEN_KERNEL_FLAGS_H
#define ZETAHEN_KERNEL_FLAGS_H

#include <stdint.h>

/* Snapshot of the four security_flags-struct fields, taken BEFORE any
 * write. target_id 0x83 (CEX) on retail is both the confirmation signal
 * and the revert value. Never write without a snapshot on file. */
struct zeta_kflags_orig {
    uint32_t security_flags;
    uint8_t  target_id;
    uint32_t qa_flags;
    uint8_t  utoken_flags;
};

/* Read the struct + its neighborhood (texture gate). Fills *out with the
 * current values and caches them for restore. Returns 0 on success;
 * -12 if the neighborhood is all zeros (wrong base / moved layout:
 * refuse — never write against a dead-looking struct). */
int zetahen_read_flag_originals(unsigned int fw, struct zeta_kflags_orig *out);

/* Last successful snapshot (from read or from before an enable). */
int zetahen_get_flag_originals(struct zeta_kflags_orig *out);

/* Restore the cached originals (revert target_id 0x82 -> retail state). */
int zetahen_restore_flag_originals(void);

/* Enable native Debug Settings on the given firmware (0x1400/0x1410).
 * Takes the originals snapshot first; refuses on a zero neighborhood.
 * Return 0 on success; negative codes are reported to the host page.
 * Note: native visibility also needs the user to fully exit Settings
 * and reopen it (predicate runs at menu-tree rebuild). */
int zetahen_enable_debug_settings(unsigned int fw);

#endif
