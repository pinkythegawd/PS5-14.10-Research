/* zetaHEN expanded plugin API (header-only).
 * Plugins are payload ELFs (etaHEN plugin format inherited) that include
 * this header to reach zetaHEN services. Every call is a stub until the
 * daemon-side RPC table is registered at boot. */
#ifndef ZETA_PLUGIN_API_H
#define ZETA_PLUGIN_API_H

#include <stdint.h>

/* returned by the zetaHEN daemon describing the plugin environment */
struct zeta_plugin_info {
    unsigned fw;             /* firmware, e.g. 0x1410 */
    char     title_id[16];   /* current foreground game (empty in shell) */
    int      game_running;
};

/* service request opcodes (daemon-side table, versioned) */
enum zeta_svc {
    ZETA_SVC_PING          = 0x100,   /* -> 0x5AE7AA */
    ZETA_SVC_PLUGIN_INFO   = 0x101,   /* struct zeta_plugin_info */
    ZETA_SVC_TRAINER_APPLY = 0x102,   /* apply cheat entry */
    ZETA_SVC_TRAINER_FREEZE= 0x103,
    ZETA_SVC_MACRO_SET     = 0x104,   /* switch turbo/remap profile */
    ZETA_SVC_PROFILE_APPLY = 0x105,   /* apply a game profile */
    ZETA_SVC_LATENCY_SET   = 0x106,
    ZETA_SVC_HUD_WIDGET    = 0x107,   /* enable/disable a HUD widget */
    ZETA_SVC_HOST_GET      = 0x108,   /* fetch from the kit host */
};

/* Plugin entry point: called once on load. Returning nonzero unloads. */
int zeta_plugin_main(void);

/* Convenience registration the daemon scans for (in the plugin's .so/elf). */
__attribute__((used, section("zetahen_plugin")))
static const char ZETA_PLUGIN_MAGIC[] = "ZETAHEN-PLUGIN-API-1";

#endif
