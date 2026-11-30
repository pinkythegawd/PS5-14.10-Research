/* zetaHEN crash reports: uploads daemon crash context to the kit host page.
 *
 * etaHEN already writes etaHEN_crash.log; zetaHEN additionally POSTs the last
 * crash lines to the host, which stores them in captures/ and shows them on
 * the community status page (host/captures/beacons_*.log). No internet
 * needed - the kit host is on the LAN. */
#include "zetahen.h"
#include "zeta_modules.h"

#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>

static char HOST_IP[64] = "10.0.0.80";

int zeta_crashreport_set_host(const char *ip) {
    if (!ip) return -1;
    snprintf(HOST_IP, sizeof(HOST_IP), "%s", ip);
    return 0;
}

/* POST body to /beacon/ZETA-CRASH (the kit host's beacon endpoint) */
int zeta_crashreport_send(const char *report, int len) {
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) return -1;
    struct sockaddr_in sa;
    memset(&sa, 0, sizeof(sa));
    sa.sin_family = AF_INET;
    sa.sin_port   = htons(80);
    if (inet_pton(AF_INET, HOST_IP, &sa.sin_addr) != 1) { close(fd); return -2; }
    if (connect(fd, (struct sockaddr *)&sa, sizeof(sa)) < 0) { close(fd); return -3; }

    char hdr[256];
    snprintf(hdr, sizeof(hdr),
             "POST /beacon/ZETA-CRASH HTTP/1.0\r\nHost: %s\r\n"
             "Content-Type: text/plain\r\nContent-Length: %d\r\n\r\n",
             HOST_IP, len);
    send(fd, hdr, strlen(hdr), 0);
    send(fd, report, len, 0);
    close(fd);
    return 0;
}

int zeta_crashreport_init(unsigned fw) { (void)fw; return 0; }
