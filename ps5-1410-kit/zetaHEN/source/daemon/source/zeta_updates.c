/* zetaHEN auto-updates: self, plugins, and cheat DBs from the kit host.
 *
 *  - self:     poll /zeta/queue.json -> {"next": "zetaHEN.elf"} -> download
 *              to /data/etaHEN/zetaHEN.update, verify, swap, relaunch daemon
 *  - plugins:  /zeta/queue.json -> {"plugins": ["name.elf", ...]}
 *  - cheat DB: per-title pull on game launch (see zeta_trainer.c)
 * All optional: no queue file = nothing happens. */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

extern int zetahen_http_get(const char *ip, const char *path,
                            void *out, uint32_t size, uint32_t *got);

static char HOST_IP[64] = "10.0.0.80";   /* configurable in Toolbox */

int zeta_updates_set_host(const char *ip) {
    if (!ip) return -1;
    snprintf(HOST_IP, sizeof(HOST_IP), "%s", ip);
    return 0;
}

/* periodic tick from the daemon's worker thread */
int zeta_updates_tick(void) {
    char buf[1024]; uint32_t got = 0;
    if (zetahen_http_get(HOST_IP, "/zeta/queue.json", buf, sizeof(buf) - 1, &got) != 0)
        return -1;   /* host down; retry next tick */
    buf[got] = '\0';
    /* TODO: parse with cJSON (already linked in the daemon); on "next":
     *   download -> /data/etaHEN/zetaHEN.update -> verify ELF magic ->
     *   atomic rename over the running payload path -> trigger daemon
     *   restart via the existing relaunch helper. */
    return 0;
}

int zeta_updates_init(unsigned fw) {
    (void)fw;
    printf("[%s] updates: polling %s/zeta/queue.json\n", ZETAHEN_TAG, HOST_IP);
    return 0;
}
