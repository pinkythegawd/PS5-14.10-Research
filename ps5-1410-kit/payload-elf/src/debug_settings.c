/* Debug-settings enabler patch table (SKELETON).
 *
 * The patch family is the same one etaHEN-style enablers use: flip the
 * shellUI policy switches that gate the Settings > Debug menu, and unhook
 * the "not a devkit" guard on the settings loader. The exact 14.10 offsets
 * and byte patterns must come from the calibration dump produced by
 * stage-2 of the WebKit chain; the table below carries the structure and
 * placeholder markers so the calibration run can fill them mechanically.
 */
#include "payload.h"

#define PATCH_KIND_TEXT 0
#define PATCH_KIND_DATA 1

/* TODO(14.10 calibration): fill from the module dump. Keep verify[] so a
   wrong firmware/offset is refused instead of corrupting memory. */
static struct patch_entry g_patches[] = {
    { .vaddr = 0, .name = "debug_menu_gate   (shellUI) - PLACEHOLDER",
      .patch  = {0x90, 0x90, 0x90, 0x90}, .verify = {0}, .len = 4, .kind = PATCH_KIND_TEXT },
    { .vaddr = 0, .name = "devkit_role_guard (security) - PLACEHOLDER",
      .patch  = {0xEB, 0x0C},             .verify = {0}, .len = 2, .kind = PATCH_KIND_TEXT },
    { .vaddr = 0, .name = "settings_policy_flag        - PLACEHOLDER",
      .patch  = {0x01},                   .verify = {0}, .len = 1, .kind = PATCH_KIND_DATA },
};

void debug_settings_enable(void) {
    /* apply_patch loop lands here once the primitive exists:
     *   for each entry: verify[] matches -> write patch[] -> log
     *   mismatch        -> refuse, beacon the failed entry name        */
}
