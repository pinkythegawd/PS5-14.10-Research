/* zetaHEN feature dispatcher - bring-up order and health reporting.
 * Every module fails soft: a failing feature logs and disables itself,
 * the daemon keeps running (stability promise). */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

struct zeta_module {
    const char *name;
    int (*init)(unsigned fw);
};

static const struct zeta_module MODULES[] = {
    { "trainer",        zeta_trainer_init },
    { "profiles",       zeta_profiles_init },
    { "macros",         zeta_macros_init },
    { "savemgr",        zeta_savemgr_init },
    { "quickresume",    zeta_quickresume_init },
    { "latency",        zeta_latency_init },
    { "hud",            zeta_hud_init },
    { "updates",        zeta_updates_init },
    { "crashreport",    zeta_crashreport_init },
    { "filemgr",        zeta_filemgr_init },
    { "chiaki",         zeta_chiaki_init },
    { "updateblock",    zeta_updateblock_init },
    { "i18n",           zeta_i18n_init },
    { "settings_sync",  zeta_settings_sync_init },
};

int zetahen_features_init(unsigned fw) {
    int ok = 0, fail = 0;
    for (unsigned i = 0; i < sizeof(MODULES) / sizeof(MODULES[0]); i++) {
        int rc = MODULES[i].init(fw);
        if (rc == 0) {
            ok++;
            printf("[%s] module up: %s\n", ZETAHEN_TAG, MODULES[i].name);
        } else {
            fail++;
            printf("[%s] module DISABLED (%d): %s\n", ZETAHEN_TAG, rc, MODULES[i].name);
        }
    }
    printf("[%s] features: %d up, %d disabled (fw 0x%04x)\n", ZETAHEN_TAG, ok, fail, fw);
    return fail ? 1 : 0;   /* daemon continues regardless */
}
