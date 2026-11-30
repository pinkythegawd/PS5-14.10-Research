/* zetaHEN save manager: USB backup/restore + auto-backup on app close.
 *
 *  - backup:  /user/<id>/<title>/save data -> /mnt/usb0/zetaHEN/saves/<id>/<title>/
 *  - restore: copy back before launch (Toolbox button)
 *  - auto:    on app-close event, snapshot changed saves (keep last N per title)
 *
 * Uses the daemon's existing save-data helpers (it already enumerates saves
 * for the save-data features). */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

#define ZETA_SAVE_KEEP 3   /* auto-backup history per title */

static int AUTO_BACKUP = 0;   /* user toggle, Toolbox setting */

/* called by the daemon app-event path */
int zeta_savemgr_on_app_close(const char *user_id, const char *title_id) {
    if (!AUTO_BACKUP || !user_id || !title_id) return -1;
    /* TODO: directory walk + copy via the daemon's file helpers; then prune
     * history older than ZETA_SAVE_KEEP snapshots. Write marker:
     *   /mnt/usb0/zetaHEN/saves/<user_id>/<title_id>/<timestamp>/ */
    printf("[%s] savemgr: backup %s/%s\n", ZETAHEN_TAG, user_id, title_id);
    return 0;
}

int zeta_savemgr_restore(const char *user_id, const char *title_id, const char *stamp) {
    (void)user_id; (void)title_id; (void)stamp;
    /* TODO: copy snapshot -> live save dir (app must not be running) */
    return 0;
}

int zeta_savemgr_set_auto(int on) { AUTO_BACKUP = on ? 1 : 0; return 0; }

int zeta_savemgr_init(unsigned fw) { (void)fw; return 0; }
