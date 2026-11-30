"""Galberik host, modified for the ZigZag kit: + zetaHEN loader + full capture.

Upstream: https://github.com/Andrew-dll/galberik-userland (MIT, vendored at
www/galberik/ - commit f453bcfe382e93b473bd7420fb8ee31bf1429ebf).

Kept from upstream:
  - HTTPS chain serving (User's Guide entry, locale rewrite, untrusted cert)
  - fake DNS subprocess (scripts/fakedns.py, config/dns.conf)
  - beacon console logging, POST dump handling

Added for the kit:
  - zetaHEN loader: plain-HTTP listener (:80 by default) answering the
    daemon's pull protocol (see zetaHEN/source/daemon/source/zetahen_host_loader.c):
        GET /payload/<name>.elf   -> kit payload dir (zetaHEN.bin etc.)
        GET /zeta/queue.json      -> {"next": "<file>.elf"} hot-swap queue
  - EVERYTHING is persisted as JSON lines into captures/:
        dns_*.log     every DNS line the fake DNS prints (all queries)
        http_*.log    every page hit incl. the console's UA (firmware string)
        beacons_*.log chain beacons, SAME SCHEMA as server.py's captures
  - threaded HTTPS (upstream used a single-threaded server)
  - missing /document/... paths fall back to the chain index instead of 404
  - private-IP warning for external (Discord tester) hosting

Run from ps5-1410-kit/host/:
    sudo python3 galberik_host.py                 (binds 443/80/53)
    python3 galberik_host.py --ip <public-ip>     external/Discord testers
"""
import argparse
import datetime
import functools
import http.server
import ipaddress
import json
import os
import re
import signal
import socket
import socketserver
import ssl
import subprocess
import sys
import threading
import time

BASE = os.path.dirname(os.path.abspath(__file__))
CHAIN_ROOT = os.path.join(BASE, "www", "galberik")          # static root (document/en/ps5)
PAYLOAD_DIR = os.path.join(BASE, "www", "payload")          # zetaHEN payload ELFs / .bin
QUEUE_FILE = os.path.join(BASE, "www", "zeta", "queue.json")
CAPTURES = os.path.join(BASE, "captures")
CONFIG_DIR = os.path.join(BASE, "config")
DNS_CONF = os.path.join(CONFIG_DIR, "dns.conf")
DNS_SCRIPT = os.path.join(CHAIN_ROOT, "scripts", "fakedns.py")
CERT_FILE = os.path.join(BASE, "cert", "cert.pem")
KEY_FILE = os.path.join(BASE, "cert", "key.pem")
FALLBACK_CERT = os.path.join(CHAIN_ROOT, "certs", "localhost.pem")
DUMP_DIR = os.path.join(BASE, "dump")
os.makedirs(CAPTURES, exist_ok=True)
os.makedirs(DUMP_DIR, exist_ok=True)


def capture_log(kind, entry):
    """JSON line into captures/<kind>_YYYYMMDD.log (server.py-compatible)."""
    try:
        fname = datetime.datetime.now().strftime(kind + "_%Y%m%d.log")
        with open(os.path.join(CAPTURES, fname), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


class RequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTPS side: the Galberik chain + beacon capture."""

    def log_request(self, code="-", size="-"):
        if not self.path.startswith("/beacon/"):
            print("[LOG] %s %s %s" % (self.command, self.path, code), flush=True)

    def log_error(self, fmt, *args):
        print("[LOG][ERR] " + (fmt % args), flush=True)

    def access_log(self):
        capture_log("http", {
            "time": now(), "ip": self.client_address[0],
            "method": self.command, "path": self.path[:300],
            "ua": (self.headers.get("User-Agent") or "")[:200],
        })

    def replace_locale(self):
        self.path = re.sub(r"^\/document\/(\w{2})\/ps5", "/document/en/ps5", self.path)

    def send_chain_index(self):
        idx = os.path.join(CHAIN_ROOT, "document", "en", "ps5", "index.html")
        with open(idx, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.access_log()
        self.replace_locale()
        if self.path.startswith("/scripts/") or self.path.startswith("/config/"):
            self.send_error(404)
            return None
        if self.path.startswith("/beacon/") or self.path == "/beacon":
            return self.beacon()
        # missing guide subpath -> chain index (the console opens subpaths)
        if self.path.startswith("/document/"):
            candidate = os.path.join(CHAIN_ROOT, self.path.lstrip("/").split("?")[0])
            if not os.path.isfile(candidate):
                self.path = "/document/en/ps5/index.html"
        return super().do_GET()

    def do_POST(self):
        self.access_log()
        self.replace_locale()
        if self.path.startswith("/beacon/"):
            return self.beacon()

        tn = self.path.lstrip("/document/en/ps5/")
        print("!POST!: tn:\n" + tn, flush=True)
        fn = tn
        if not tn.startswith("T_"):
            if fn != "a.bin":
                print("!POST!: INFO: " + str(self.rfile.read(int(self.headers["Content-length"] or 0))), "utf-8", flush=True)
                return
            fn = time.strftime("%Y%m%d-%H%M%S") + ".bin"

        out_path = os.path.join(DUMP_DIR, os.path.basename(fn))
        print("!POST!: " + self.path + " -->> " + out_path, flush=True)
        data = self.rfile.read(int(self.headers["Content-length"] or 0))
        with open(out_path, "wb") as f:
            f.write(data)
        capture_log("dump", {"time": now(), "ip": self.client_address[0],
                             "path": self.path[:300], "file": os.path.basename(out_path),
                             "bytes": len(data)})
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()

    def beacon(self):
        tag = self.path[len("/beacon/"):]
        data = self.rfile.read(int(self.headers.get("Content-Length", 0) or 0)).decode("utf-8", "replace")
        print("[LOG] beacon %s %s" % (tag, data), flush=True)
        capture_log("beacons", {
            "time": now(), "ip": self.client_address[0],
            "marker": tag, "body": data[:32768],
            "ua": (self.headers.get("User-Agent") or "")[:200],
        })
        self.send_response(204)
        self.end_headers()


class PayloadHandler(http.server.SimpleHTTPRequestHandler):
    """Plain-HTTP side: the zetaHEN daemon pull protocol (port 80).

    The daemon's host loader fetches /payload/<name>.elf and
    /zeta/queue.json over plain HTTP (zetahen_host_loader.c: ZETA_HOST_PORT 80).
    Beacons are accepted here too so a future HTTP-side beacon flow works.
    """

    def log_request(self, code="-", size="-"):
        if not self.path.startswith("/beacon/"):
            print("[payload] %s %s %s" % (self.command, self.path, code), flush=True)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p.startswith("/beacon/") or p == "/beacon":
            return self.beacon()
        if p.startswith("/payload/"):
            name = os.path.basename(p[len("/payload/"):])
            full = os.path.join(PAYLOAD_DIR, name)
            if name and os.path.isfile(full):
                with open(full, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                print("[payload] served %s (%d bytes)" % (name, len(data)), flush=True)
                capture_log("payload", {"time": now(), "ip": self.client_address[0],
                                        "file": name, "bytes": len(data)})
            else:
                self.send_error(404)
            return
        if p == "/zeta/queue.json":
            try:
                with open(QUEUE_FILE, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                self.send_error(404)
            return
        self.send_error(404)

    def do_POST(self):
        if self.path.startswith("/beacon/") or self.path == "/beacon":
            return self.beacon()
        self.send_error(404)

    def beacon(self):
        tag = self.path[len("/beacon/"):]
        data = self.rfile.read(int(self.headers.get("Content-Length", 0) or 0)).decode("utf-8", "replace")
        print("[LOG] beacon %s %s" % (tag, data), flush=True)
        capture_log("beacons", {
            "time": now(), "ip": self.client_address[0],
            "marker": tag, "body": data[:32768],
            "ua": (self.headers.get("User-Agent") or "")[:200],
        })
        self.send_response(204)
        self.end_headers()


class ThreadingHTTPServer(http.server.ThreadingHTTPServer):
    daemon_threads = True


class ThreadingDNSServer(socketserver.ThreadingUDPServer):
    allow_reuse_address = True
    daemon_threads = True


def stop(signum, frame):
    raise KeyboardInterrupt


def local_ip():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("1.1.1.1", 80))
        return sock.getsockname()[0]
    except OSError:
        return None
    finally:
        sock.close()


def ensure_cert():
    if os.path.isfile(CERT_FILE) and os.path.isfile(KEY_FILE):
        return CERT_FILE, KEY_FILE
    if os.path.isfile(FALLBACK_CERT):
        return FALLBACK_CERT, FALLBACK_CERT  # combined cert+key file
    print("[LOG][ERR] no TLS material: expected %s or %s" % (CERT_FILE, FALLBACK_CERT), flush=True)
    return None, None


def start_dns_internal(ip, port):
    """Kit's in-process DNS (from server.py): handles AAAA for hijacked
    domains with an EMPTY authoritative answer. Upstream fakedns matches
    only A-type rules; on an IPv6-capable network the console prefers the
    AAAA path, falls through to upstream and lands on the REAL guide.
    This is the default engine."""
    import server as kit_server
    kit_server.DNSRequest.server_ip = ip
    kit_server.DNSRequest.upstream = "8.8.8.8"
    srv = kit_server.DNSServer(("0.0.0.0", port), kit_server.DNSRequest)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def start_dns_fakedns(ip, port):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(DNS_CONF, "w") as f:
        f.write("A manuals.playstation.net %s\n" % ip)
    if not os.path.isfile(DNS_SCRIPT):
        print("[LOG][ERR] fake DNS script missing: " + DNS_SCRIPT, flush=True)
        return None

    process = subprocess.Popen(
        [sys.executable, "-u", DNS_SCRIPT, "-c", DNS_CONF, "-p", str(port)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
    )
    time.sleep(1)
    if process.poll() is not None:
        return None

    def reader(proc):
        for line in proc.stdout:
            line = line.rstrip("\n")
            if line:
                print(">> " + line, flush=True)
                capture_log("dns", {"time": now(), "line": line[:300]})
        capture_log("dns", {"time": now(), "line": "[fakedns exited]"})

    threading.Thread(target=reader, args=(process,), daemon=True).start()
    return process


def start_dns(ip, port, engine="internal"):
    if engine == "internal":
        try:
            return start_dns_internal(ip, port)
        except OSError as error:
            print("[LOG][ERR] internal dns failed on port %d: %s" % (port, error), flush=True)
            return None
    return start_dns_fakedns(ip, port)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=os.environ.get("PS5_HOST_PORT", "443"))
    parser.add_argument("--http-port", default=os.environ.get("PS5_HTTP_PORT", "80"))
    parser.add_argument("--dns-port", default=os.environ.get("PS5_DNS_PORT", "53"))
    parser.add_argument("--ip", default=os.environ.get("PS5_IP", ""))
    parser.add_argument("--no-dns", action="store_true")
    parser.add_argument("--dns-engine", choices=["internal", "fakedns"], default="internal",
                        help="internal = kit DNS (AAAA-safe, JSON logs); fakedns = upstream script")
    args = parser.parse_args()

    try:
        port = int(args.port)
        http_port = int(args.http_port)
        dns_port = int(args.dns_port)
    except ValueError:
        print("[LOG][ERR] invalid port", flush=True)
        return 1

    ip = args.ip or local_ip()
    if not ip:
        print("[LOG][ERR] cannot detect local IP, use --ip", flush=True)
        return 1

    certfile, keyfile = ensure_cert()
    if not certfile:
        return 1

    dns_process = None
    if not args.no_dns:
        dns_process = start_dns(ip, dns_port)
        if dns_process is None:
            print("[LOG][ERR] dns failed on port %d" % dns_port, flush=True)
            return 1
        if ipaddress.ip_address(ip).is_private:
            print("[LOG][WARN] %s is a LAN address - Discord testers over the" % ip, flush=True)
            print("[LOG][WARN] internet need a port-forwarded host + --ip <public-ip>.", flush=True)
            print("[LOG][WARN] forward UDP %d + TCP %d/%d to this machine." % (dns_port, http_port, port), flush=True)

    handler = functools.partial(RequestHandler, directory=CHAIN_ROOT)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=certfile, keyfile=keyfile)

    # HTTPS :port - the chain page (blocking, main thread)
    try:
        httpd = ThreadingHTTPServer(("0.0.0.0", port), handler)
    except OSError as error:
        print("[LOG][ERR] cannot bind port %d: %s" % (port, error), flush=True)
        if dns_process is not None:
            dns_process.terminate()
        return 1
    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)

    # plain HTTP :http_port - the zetaHEN daemon pull protocol
    try:
        payload_httpd = ThreadingHTTPServer(("0.0.0.0", http_port), PayloadHandler)
    except OSError as error:
        print("[LOG][ERR] cannot bind plain-HTTP port %d: %s" % (http_port, error), flush=True)
        print("[LOG][ERR] the zetaHEN daemon pulls payloads from port %d" % http_port, flush=True)
        if dns_process is not None:
            dns_process.terminate()
        return 1
    threading.Thread(target=payload_httpd.serve_forever, daemon=True).start()

    signal.signal(signal.SIGTERM, stop)
    print("[LOG] https[%s]:%d (chain)  http[%s]:%d (zetaHEN loader)  dns:%s"
          % (ip, port, ip, http_port, "off" if args.no_dns else dns_port), flush=True)
    print("[LOG] captures -> %s" % CAPTURES, flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        payload_httpd.shutdown()
        if dns_process is not None:
            dns_process.terminate()
            try:
                dns_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                dns_process.kill()
            print("[LOG] dns stopped", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
