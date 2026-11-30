/* zetaHEN Remote Play: one-click Chiaki connect + bitrate unlock.
 *
 * The research tree already ships Chiaki tooling (tools/chiaki-mcp/); the
 * Toolbox gets a Remote Play menu that:
 *   - stores the PSN refresh token once (Toolbox setup, like etaHEN's RP menu)
 *   - one-click connects via the chiaki integration
 *   - unlocks the bitrate cap for LAN streaming (needs the R/W primitive)
 */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

static char RP_TOKEN[512] = {0};
static int  BITRATE_UNLOCK = 0;

int zeta_chiaki_set_token(const char *tok) {
    if (!tok) return -1;
    snprintf(RP_TOKEN, sizeof(RP_TOKEN), "%s", tok);
    /* TODO: persist under ZETAHEN_DATA_DIR "/rp_token" with same protection
     * as etaHEN's RP token storage */
    return 0;
}

int zeta_chiaki_set_bitrate_unlock(int on) {
    BITRATE_UNLOCK = on;
    /* TODO: patch the streaming bitrate cap via the kernel primitive */
    return 0;
}

int zeta_chiaki_connect(const char *console_ip) {
    (void)console_ip;
    /* TODO: launch the chiaki client with the stored token (research-tree
     * tools/chiaki-mcp/chiaki_keys.py documents the token/keys format) */
    printf("[%s] chiaki connect (skeleton)\n", ZETAHEN_TAG);
    return 0;
}

int zeta_chiaki_init(unsigned fw) { (void)fw; BITRATE_UNLOCK = 0; return 0; }
