/* zetaHEN web file manager: browser UI on the kit host, files on the console.
 *
 * Flow: the gamer opens http://<host-ip>/zeta/filemgr.html, which asks for
 * the console IP once, then talks to the daemon's built-in HTTP server
 * (libmicrohttpd is already linked into the daemon for its FTP/REST needs):
 *
 *   GET  http://<console>/zeta/api/list?path=/data     -> JSON listing
 *   GET  http://<console>/zeta/api/read?path=...      -> file bytes
 *   POST http://<console>/zeta/api/write?path=...     <- file bytes
 *   GET  http://<console>/zeta/api/delete?path=...
 *
 * All paths are jailed under /data, /mnt/usb0, /user (no system paths). */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>

static const char *ALLOWED_ROOTS[] = { "/data/", "/mnt/usb0/", "/user/" };

/* path jail: refuse anything outside the allowed roots (no traversal) */
int zeta_filemgr_path_ok(const char *path) {
    if (!path) return 0;
    for (unsigned i = 0; i < sizeof(ALLOWED_ROOTS) / sizeof(ALLOWED_ROOTS[0]); i++) {
        const char *r = ALLOWED_ROOTS[i];
        if (strncmp(path, r, strlen(r)) == 0) {
            if (strstr(path, "..")) return 0;   /* no traversal */
            return 1;
        }
    }
    return 0;
}

/* daemon REST handlers (registered with the daemon's microhttpd routes) */
int zeta_filemgr_api_list(const char *path, char *out, int out_size) {
    if (!zeta_filemgr_path_ok(path)) return -1;
    /* TODO: directory walk -> JSON array; reuse daemon FTP dir helpers */
    (void)out; (void)out_size;
    return 0;
}
int zeta_filemgr_api_read(const char *path, char *out, int out_size) {
    if (!zeta_filemgr_path_ok(path)) return -1;
    (void)out; (void)out_size;
    return 0;
}
int zeta_filemgr_api_write(const char *path, const char *body, int len) {
    if (!zeta_filemgr_path_ok(path)) return -1;
    (void)body; (void)len;
    return 0;
}

int zeta_filemgr_init(unsigned fw) { (void)fw; return 0; }
