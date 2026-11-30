/* zetaHEN settings sync: export/import the whole Toolbox config.
 *
 * Export:  /data/etaHEN/zetaHEN/config.json -> /mnt/usb0/zetaHEN/config.json
 *          (and optionally POSTed to the host for community presets)
 * Import:  reverse direction; Toolox "Presets" menu lists host presets at
 *          /zeta/presets/ for one-tap apply. */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

extern int zetahen_http_get(const char *ip, const char *path,
                            void *out, uint32_t size, uint32_t *got);

static const char *CONFIG = ZETAHEN_DATA_DIR "/zetaHEN_config.json";

int zeta_settings_export_usb(void) {
    /* TODO: copy CONFIG -> /mnt/usb0/zetaHEN/config.json */
    printf("[%s] settings export %s (skeleton)\n", ZETAHEN_TAG, CONFIG);
    return 0;
}

int zeta_settings_import_usb(void) {
    /* TODO: copy /mnt/usb0/zetaHEN/config.json -> CONFIG, then reload */
    printf("[%s] settings import -> %s (skeleton)\n", ZETAHEN_TAG, CONFIG);
    return 0;
}

int zeta_settings_import_host(const char *preset) {
    char path[128], buf[8192]; uint32_t got = 0;
    snprintf(path, sizeof(path), "/zeta/presets/%s.json", preset);
    if (zetahen_http_get("10.0.0.80", path, buf, sizeof(buf) - 1, &got) != 0)
        return -1;
    /* TODO: write to CONFIG + reload (daemon re-reads its ini/json on change) */
    (void)got;
    return 0;
}

int zeta_settings_sync_init(unsigned fw) { (void)fw; return 0; }
