/* zetaHEN update-blocker widget: live "PSN blocked" status.
 *
 * Polls the kit host DNS status endpoint; the Toolbox shows a green/red
 * indicator so gamers KNOW their console cannot auto-update or phone home. */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

extern int zetahen_http_get(const char *ip, const char *path,
                            void *out, uint32_t size, uint32_t *got);

static char HOST_IP[64] = "10.0.0.80";
static int  BLOCK_OK    = -1;   /* -1 unknown, 0 blocked (good), 1 not blocked */

int zeta_updateblock_set_host(const char *ip) {
    if (!ip) return -1;
    snprintf(HOST_IP, sizeof(HOST_IP), "%s", ip);
    return 0;
}

int zeta_updateblock_tick(void) {
    char buf[512]; uint32_t got = 0;
    if (zetahen_http_get(HOST_IP, "/status", buf, sizeof(buf) - 1, &got) == 0) {
        BLOCK_OK = 0;   /* kit host reachable -> DNS blocking is active */
    } else {
        BLOCK_OK = 1;   /* cannot confirm -> warn the user */
    }
    return BLOCK_OK;
}

int zeta_updateblock_get(void) { return BLOCK_OK; }

int zeta_updateblock_init(unsigned fw) { (void)fw; return 0; }
