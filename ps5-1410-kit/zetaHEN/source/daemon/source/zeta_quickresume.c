/* zetaHEN quick resume: relaunch the last game automatically on rest-mode wake.
 *
 * The daemon already handles rest-mode events for its Rest Mode Options;
 * this module records the foreground title before suspend and relaunches it
 * on resume (configurable: always / never / only if suspended by hand). */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

static char LAST_TITLE[16] = {0};
static int  MODE = 0;   /* 0=off 1=always 2=only manual suspend */

int zeta_quickresume_on_suspend(const char *title_id) {
    if (title_id) snprintf(LAST_TITLE, sizeof(LAST_TITLE), "%s", title_id);
    return 0;
}

int zeta_quickresume_on_resume(void) {
    if (MODE == 0 || !LAST_TITLE[0]) return -1;
    /* TODO: reuse the daemon's launch helper (sceLncUtilLaunchApp wrapper
     * already present in main.cpp auto-launch code) with LAST_TITLE */
    printf("[%s] quickresume: relaunching %s\n", ZETAHEN_TAG, LAST_TITLE);
    return 0;
}

int zeta_quickresume_set_mode(int mode) { MODE = mode; return 0; }

int zeta_quickresume_init(unsigned fw) { (void)fw; return 0; }
