/* zetaHEN Toolbox translations: community multi-language support.
 *
 * Strings resolve through zeta_i18n(id); the active language is a Toolbox
 * setting. Languages ship as JSON under
 *   /data/etaHEN/zetaHEN/lang/<code>.json  (also pullable from the host)
 * The Discord community contributes translations. */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

static char LANG[8] = "en";   /* two-letter code */

int zeta_i18n_set_lang(const char *code) {
    if (!code) return -1;
    snprintf(LANG, sizeof(LANG), "%s", code);
    /* TODO: load ZETAHEN_DATA_DIR "/lang/<code>.json" into the string table;
     * fall back to English keys for any missing id. */
    return 0;
}

const char *zeta_i18n(int id) {
    (void)id;
    /* TODO: table lookup; return the key itself when a translation is
     * missing so menus never render empty. */
    return "";
}

int zeta_i18n_init(unsigned fw) { (void)fw; snprintf(LANG, sizeof(LANG), "en"); return 0; }
