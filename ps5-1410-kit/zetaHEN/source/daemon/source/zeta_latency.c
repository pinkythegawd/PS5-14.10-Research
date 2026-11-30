/* zetaHEN latency mode: the "tournament" toggle.
 *
 * Bundle of low-latency settings applied/removed as one:
 *   - disable HDMI-CEC standby (console stays awake when TV sleeps)
 *   - request VRR / 120Hz output where the game supports it
 *   - skip rest-mode auto-suspend while in game
 *   - (optional) reduce controller polling interval via the macros module
 *
 * Applied per game via profiles, or globally from the Toolbox. */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>

static int LATENCY_ON = 0;

int zeta_latency_set(int on) {
    if (on == LATENCY_ON) return 0;
    /* TODO per knob:
     *  - CEC: registry setting via the daemon's registry helpers
     *  - VRR: video output option via the display service the daemon uses
     *         for its custom resolution features
     *  - suspend: kernel policy knob once the R/W primitive is live */
    LATENCY_ON = on;
    printf("[%s] latency mode %s\n", ZETAHEN_TAG, on ? "ON" : "OFF");
    return 0;
}

int zeta_latency_get(void) { return LATENCY_ON; }

int zeta_latency_init(unsigned fw) { (void)fw; LATENCY_ON = 0; return 0; }
