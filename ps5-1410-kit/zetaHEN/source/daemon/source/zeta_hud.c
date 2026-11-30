/* zetaHEN HUD: battery / temps / network ping widgets on the game overlay.
 *
 * etaHEN's overlay channel (game overlay menu) already draws on-screen
 * elements; zetaHEN adds data widgets:
 *   - controller battery (daemon sees battery via its shortcut features)
 *   - SoC/APU temperature (same sensor path the daemon's status features use)
 *   - network latency ping to a chosen target (default: the kit host)
 * Widgets toggle per game or globally, positioned by the overlay menu. */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>

struct zeta_widget { int enabled; int x; int y; };
static struct zeta_widget WIDGETS[3] = {   /* 0=battery 1=temp 2=ping */
    {0, 24, 24}, {0, 24, 56}, {0, 24, 88}
};

int zeta_hud_set(int widget, int on) {
    if (widget < 0 || widget > 2) return -1;
    WIDGETS[widget].enabled = on;
    return 0;
}

/* render tick, called from the overlay draw loop */
int zeta_hud_draw(char *out, int out_size) {
    int n = 0;
    if (WIDGETS[0].enabled) n += snprintf(out + n, out_size - n, "BAT --%%\n");   /* TODO: real sensor */
    if (WIDGETS[1].enabled) n += snprintf(out + n, out_size - n, "TMP --C\n");    /* TODO: real sensor */
    if (WIDGETS[2].enabled) n += snprintf(out + n, out_size - n, "NET --ms\n");   /* TODO: ping */
    return n;
}

int zeta_hud_init(unsigned fw) { (void)fw; return 0; }
