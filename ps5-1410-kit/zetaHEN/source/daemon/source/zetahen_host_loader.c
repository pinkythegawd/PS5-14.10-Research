/* zetaHEN one-click host loader.
 *
 * Fetches payload ELFs straight from the local kit host
 * (see ../../../host/server.py) over plain HTTP, so a gamer never touches a
 * payload-sender script: the console's own browser page (User's Guide -> this
 * host) registers / triggers, zetaHEN daemon pulls and runs the ELF.
 *
 *   GET  http://<host-ip>/payload/<name>.elf
 *   GET  http://<host-ip>/zeta/queue.json   -> {"next": "trainer.elf"} etc.
 *
 * Deliberately tiny and synchronous: called from the daemon's loader thread
 * only, no big dependencies, fails soft (retry next tick).
 */
#include "zetahen.h"

#include <arpa/inet.h>
#include <netinet/in.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#define ZETA_HOST_PORT 80
#define ZETA_MAX_ELF   (32u * 1024u * 1024u)

/* fetch a small queue descriptor from the host; returns 0 on success */
int zetahen_host_fetch_elf(const char *host_ip, const char *path,
                           void *out, uint32_t out_size, uint32_t *got) {
    if (!host_ip || !path || !out || !got) return -1;
    *got = 0;

    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) return -2;

    struct sockaddr_in sa;
    memset(&sa, 0, sizeof(sa));
    sa.sin_family = AF_INET;
    sa.sin_port   = htons(ZETA_HOST_PORT);
    if (inet_pton(AF_INET, host_ip, &sa.sin_addr) != 1) { close(fd); return -3; }

    if (connect(fd, (struct sockaddr *)&sa, sizeof(sa)) < 0) { close(fd); return -4; }

    char req[512];
    snprintf(req, sizeof(req), "GET %s HTTP/1.0\r\nHost: %s\r\nUser-Agent: zetaHEN/%s\r\n\r\n",
             path, host_ip, ZETAHEN_VERSION);
    if (send(fd, req, strlen(req), 0) < 0) { close(fd); return -5; }

    /* header + body read; keep simple: scan for \r\n\r\n then stream body */
    char hdr[2048];
    size_t hlen = 0;
    while (hlen < sizeof(hdr) - 1) {
        char c; ssize_t r = recv(fd, &c, 1, 0);
        if (r <= 0) break;
        hdr[hlen++] = c;
        if (hlen >= 4 && !memcmp(hdr + hlen - 4, "\r\n\r\n", 4)) break;
    }
    hdr[hlen] = '\0';
    if (hlen < 12) { close(fd); return -6; }

    /* drain into out up to out_size */
    uint32_t total = 0;
    while (total < out_size && total < ZETA_MAX_ELF) {
        ssize_t r = recv(fd, (char *)out + total, out_size - total, 0);
        if (r <= 0) break;
        total += (uint32_t)r;
    }
    close(fd);

    /* minimal sanity: PS5 payload ELFs start with \x7fELF */
    if (total < 4 || memcmp(out, "\x7f""ELF", 4) != 0) return -7;
    *got = total;
    return 0;
}

/* generic HTTP GET without the ELF check (JSON cheat DBs, queue, etc.) */
int zetahen_http_get(const char *ip, const char *path,
                     void *out, uint32_t out_size, uint32_t *got) {
    int rc = zetahen_host_fetch_elf(ip, path, out, out_size, got);
    if (rc != -7) return rc;          /* pass every error through */
    return 0;                          /* ELF-magic check failed -> content OK */
}
