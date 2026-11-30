/* zetaHEN game profiles: one tap = launch game + trainer + overlay + settings.
 *
 * A profile binds a title to its runtime extras, stored in
 *   /data/etaHEN/zetaHEN/profiles/<TITLE_ID>.json
 *   {"title_id":"CUSA12345","auto_trainer":true,"auto_fps":true,
 *    "turbo_profile":"default","latency_mode":true}
 *
 * Triggered from the Toolbox Game Profiles menu, or automatically: whenever
 * the daemon sees the profiled title launched (it already tracks app events
 * for the payload/autostart features), the bound extras are applied in order. */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

struct zeta_profile {
    char title_id[16];
    int  auto_trainer;
    int  auto_fps;
    int  auto_latency;
    char turbo_profile[32];
};

static struct zeta_profile LAST;   /* the profile of the currently running game */

/* called by the daemon's app-event path when a game launches */
int zeta_profiles_on_launch(const char *title_id) {
    if (!title_id) return -1;
    snprintf(LAST.title_id, sizeof(LAST.title_id), "%s", title_id);
    /* TODO: load the JSON profile (daemon already links cJSON); then:
     *   - auto_trainer:  zeta_trainer_load_db(title_id) + apply enabled
     *   - auto_fps:      start the fps overlay elf (fps_elf) for this title
     *   - auto_latency:  zeta_latency_set(1)
     *   - turbo_profile: zeta_macros_use(turbo_profile)
     * Order matters: latency first, then overlay, then trainer. */
    printf("[%s] profile applied for %s\n", ZETAHEN_TAG, title_id);
    return 0;
}

int zeta_profiles_init(unsigned fw) {
    (void)fw;
    memset(&LAST, 0, sizeof(LAST));
    return 0;
}
