/* zetaHEN controller macros: remapping + turbo/rapid-fire.
 *
 * Input path: etaHEN already hooks the controller stack for its shortcuts
 * feature; zetaHEN layers a transform table on top:
 *
 *   /data/etaHEN/zetaHEN/macros/<name>.json
 *   {"name":"default",
 *    "remap":{"L1":"R1","R2":"R1"},
 *    "turbo":{"cross":{"period_ms":40}},
 *    "macros":[{"trigger":"L3+R3","sequence":[
 *        {"btn":"cross","ms":50},{"wait":100},{"btn":"circle","ms":50}]}]}
 *
 * Profiles are switchable per game via game profiles. */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

#define ZETA_MAX_TURBO 8

struct zeta_turbo_rule { unsigned button_mask; int period_ms; int active; };

static struct zeta_turbo_rule TURBO[ZETA_MAX_TURBO];
static int TURBO_COUNT = 0;

/* bumped by the input thread each poll (defined before first use) */
int zeta_macros_transform_tick = 0;

/* called from the daemon input thread with the current button state */
int zeta_macros_transform(unsigned *buttons_out) {
    unsigned b = *buttons_out;
    for (int i = 0; i < TURBO_COUNT; i++) {
        struct zeta_turbo_rule *r = &TURBO[i];
        if (!r->active) continue;
        if (b & r->button_mask) {
            /* square-wave the button: release on the low phase of the period */
            if ((zeta_macros_transform_tick % r->period_ms) >= (r->period_ms / 2))
                b &= ~r->button_mask;
        }
    }
    *buttons_out = b;
    return 0;
}

int zeta_macros_use(const char *profile) {
    (void)profile;
    /* TODO: load JSON profile, fill TURBO[] + remap table */
    return 0;
}

int zeta_macros_init(unsigned fw) {
    (void)fw;
    memset(TURBO, 0, sizeof(TURBO));
    TURBO_COUNT = 0;
    return 0;
}
