#!/usr/bin/env python3
"""
PS5 14.10 local host: WebKit exploit delivery + PlayStation server blocking.

One process does everything:

  HTTP  :80        serves www/ (launcher page, WebKit 14.10 exploit, all probes)
                   POST/GET /beacon/... captures probe results to captures/
  DNS   :53        - manuals.playstation.net  -> this host (User's Guide entry)
                   - *.playstation.net, *.playstation.com, *.sony*...
                     -> 0.0.0.0  (PSN / update / telemetry BLOCKED)
                   - everything else forwarded to a real upstream resolver

Run (Windows or Linux, admin/root needed for port 53):

    python server.py                          # auto-detect LAN IP
    python server.py --ip 10.0.0.80           # force the IP advertised to the PS5
    python server.py --no-dns                 # HTTP only
    python server.py --upstream 1.1.1.1       # upstream resolver for non-Sony queries

PS5 configuration:
    Settings > Network > Set Up Internet Connection > (your network) >
    Advanced Settings > DNS Settings: Manual
        Primary DNS  : <this machine's IP>
        Secondary DNS: leave blank or 8.8.8.8 (blocked domains still blocked
                       because this server answers first)

Then open Settings > User's Guide / Helpful Info -> the exploit page loads.

No Lua loader: this kit is WebKit-only. Nothing here listens on TCP 9026 and
no save-game exploit is required or referenced.
"""
import argparse
import datetime
import ipaddress
import json
import os
import socket
import socketserver
import ssl
import struct
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WWW = ROOT / "www"
CAPTURES = ROOT / "captures"
CAPTURES.mkdir(exist_ok=True)


def capture_log(kind: str, entry: dict):
    """Persist one JSON line into captures/<kind>_YYYYMMDD.log.
    Kinds: dns (every query answered), http (every page hit + UA),
    beacons (probe/exploit results)."""
    try:
        fname = datetime.datetime.now().strftime(kind + "_%Y%m%d.log")
        with open(CAPTURES / fname, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass

# ---------------------------------------------------------------- DNS policy
# This is answered with THIS host (User's Guide / Helpful Info entry point).
# Everything else under the PSN suffixes is blocked - strict, per the kit's
# policy: only the guide domain reaches this host, no other PlayStation server.
HIJACK_DOMAINS = {
    "manuals.playstation.net",
}

# Everything under these suffixes is BLOCKED (answered 0.0.0.0): PSN auth,
# trophy sync, store, updates, telemetry. This stops the console from phoning
# home (and from auto-updating) while it uses the local host.
BLOCK_SUFFIXES = (
    ".playstation.net",
    ".playstation.com",
    ".playstation.org",
    ".sonyentertainmentnet.com",
    ".sony.com",
    ".sony.net",
    ".sonyinteractive.com",
    ".sce.net",
    ".psn.com",
    ".playstation",
)
# Explicit block list for bare domains (no subdomain match)
BLOCK_DOMAINS = {
    "playstation.net",
    "playstation.com",
    "sce.net",
    "sony.com",
    "sony.net",
    "diony.dl.playstation.net",
}

def dns_policy(qname: str):
    """Return ('self', None) | ('block', None) | ('forward', None)."""
    q = qname.lower().rstrip(".")
    if q in HIJACK_DOMAINS or q.endswith(".manuals.playstation.net"):
        return "self"
    for suffix in BLOCK_SUFFIXES:
        s = suffix.strip()
        if q.endswith(s) or q == s:
            return "block"
    if q in BLOCK_DOMAINS or q.endswith("." + "playstation.net"):
        return "block"
    return "forward"


# ---------------------------------------------------------------- DNS server
class DNSRequest(socketserver.BaseRequestHandler):
    server_ip = "10.0.0.80"
    upstream = "8.8.8.8"
    log_lock = threading.Lock()

    def log(self, msg):
        with DNSRequest.log_lock:
            print(f"[dns] {msg}")

    def handle(self):
        data, sock = self.request
        try:
            qname, offset = self.parse_name(data, 12)
        except Exception:
            return
        qtype = struct.unpack("!H", data[offset:offset + 2])[0] if len(data) >= offset + 4 else 1
        action = dns_policy(qname)
        answer = {"self": self.server_ip, "block": "0.0.0.0", "forward": "upstream"}[action]
        self.log(f"{qname} qtype={qtype} -> {action} ({answer})")
        capture_log("dns", {
            "time": datetime.datetime.now().isoformat(timespec="seconds"),
            "ip": self.client_address[0],
            "qname": qname,
            "qtype": qtype,
            "action": action,
            "answer": answer,
        })

        # AAAA (qtype 28) for hijacked/blocked domains must be answered HERE
        # with an empty authoritative answer. Forwarding them upstream would
        # hand the console a real IPv6 address and it would prefer that route,
        # loading the genuine PlayStation guide over IPv6.
        if action != "forward" and qtype == 28:
            resp = self.build_response(data, [], aa=True)
        elif action == "self":
            # A record pointing at this host (User's Guide entry point).
            answers = [(qname, 1, 300, socket.inet_aton(self.server_ip))]
            resp = self.build_response(data, answers, aa=True)
        elif action == "block":
            answers = [(qname, 1, 30, socket.inet_aton("0.0.0.0"))]
            resp = self.build_response(data, answers, aa=True)
        else:
            resp = self.forward(data)
            if resp is None:
                resp = self.build_response(data, [], rcode=2)
        try:
            sock.sendto(resp, self.client_address)
        except Exception:
            pass

    @staticmethod
    def parse_name(data, offset, depth=0):
        if depth > 16:
            raise ValueError("compression pointer loop")
        labels = []
        while True:
            if offset >= len(data):
                break
            length = data[offset]
            if length == 0:
                offset += 1
                break
            if (length & 0xC0) == 0xC0:
                ptr = struct.unpack("!H", data[offset:offset + 2])[0] & 0x3FFF
                sub, _ = DNSRequest.parse_name(data, ptr, depth + 1)
                labels.extend(sub)
                offset += 2
                return labels, offset
            offset += 1
            if offset + length > len(data):
                break
            labels.append(data[offset:offset + length].decode("ascii", "replace"))
            offset += length
        return ".".join(labels), offset

    @staticmethod
    def build_response(query, answers, rcode=0, aa=False):
        tid = query[:2]
        # 0x8580: response, recursion-available, authoritative answer (aa flag)
        base = 0x8580 if aa else 0x8180
        flags = struct.pack("!H", base if rcode == 0 else 0x8182)
        header = tid + flags + struct.pack("!HHHH", 1, len(answers), 0, 0)
        body = b""
        # echo the question section
        i = 12
        while i < len(query):
            length = query[i]
            if length == 0:
                i += 1
                break
            if (length & 0xC0) == 0xC0:
                i += 2
                break
            body += query[i:i + length + 1]
            i += length + 1
        body += query[i:i + 4]
        for name, rtype, ttl, rdata in answers:
            rr = b"\xc0\x0c" + struct.pack("!HHIH", rtype, 1, ttl, len(rdata)) + rdata
            body += rr
        return header + body

    def forward(self, data):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as up:
                up.settimeout(4)
                up.sendto(data, (self.upstream, 53))
                reply, _ = up.recvfrom(4096)
                return reply
        except Exception as e:
            self.log(f"forward failed: {e}")
            return None


class DNSServer(socketserver.ThreadingUDPServer):
    allow_reuse_address = True


# ---------------------------------------------------------------- HTTP server
class ExploitHandler(SimpleHTTPRequestHandler):
    server_ip = "10.0.0.80"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WWW), **kwargs)

    def translate_path(self, path):
        # /beacon/... is handled separately; strip any query remnants already gone
        return super().translate_path(path)

    def access_log(self):
        """Persist every page hit: path + UA (the UA carries the tester's
        console firmware string)."""
        try:
            capture_log("http", {
                "time": datetime.datetime.now().isoformat(timespec="seconds"),
                "ip": self.client_address[0],
                "method": self.command,
                "path": self.path[:300],
                "ua": self.headers.get("User-Agent", "")[:200],
            })
        except Exception:
            pass

    def do_GET(self):
        self.access_log()
        # exact beacon endpoint match: /beacon or /beacon/<marker>.
        # MUST NOT match /beacon.js (the script file the page loads).
        p = self.path
        if p == "/beacon" or p.startswith("/beacon/") or p.startswith("/beacon?"):
            self.handle_beacon()
        elif p == "/status":
            self.send_status()
        else:
            # Catch-all: the User's Guide app requests paths like /guide/... ;
            # serve any existing file, otherwise the launcher (index.html).
            candidate = Path(str(WWW)) / self.path.lstrip("/").split("?")[0]
            if self.path != "/" and candidate.is_file() and WWW.resolve() in candidate.resolve().parents:
                super().do_GET()
            else:
                self.serve_index()

    def serve_index(self):
        idx = WWW / "index.html"
        data = idx.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.access_log()
        p = self.path
        if p == "/beacon" or p.startswith("/beacon/") or p.startswith("/beacon?"):
            self.handle_beacon()
        else:
            self.send_error(404)

    def handle_beacon(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length).decode("utf-8", "replace") if length else ""
            if len(body) > 32768:
                body = body[:32768]
            marker = self.path[len("/beacon"):].lstrip("/")
            ua = self.headers.get("User-Agent", "")
            line = {
                "time": datetime.datetime.now().isoformat(timespec="seconds"),
                "ip": self.client_address[0],
                "marker": marker,
                "body": body,
                "ua": ua,
            }
            fname = datetime.datetime.now().strftime("beacons_%Y%m%d.log")
            with open(CAPTURES / fname, "a", encoding="utf-8") as f:
                f.write(json.dumps(line) + "\n")
            print(f"[http] beacon {marker} from {self.client_address[0]}")
            self.send_response(204)
            self.end_headers()
        except Exception as e:
            print(f"[http] beacon error: {e}")
            try:
                self.send_response(500)
                self.end_headers()
            except Exception:
                pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def send_status(self):
        logs = sorted(CAPTURES.glob("beacons_*.log"))
        payload = {"ok": True, "server": self.server_ip, "capture_files": [p.name for p in logs[-10:]]}
        data = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        # zetaHEN kit: log every request - the console's request paths are the
        # main diagnostic for the User's Guide entry.
        try:
            print(f"[http] {self.client_address[0]} {self.command} {self.path}")
        except Exception:
            pass


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ip", default=lan_ip(), help="LAN IP the PS5 should reach (default: auto)")
    ap.add_argument("--http-port", type=int, default=80)
    ap.add_argument("--https-port", type=int, default=443)
    ap.add_argument("--no-dns", action="store_true")
    ap.add_argument("--dns-port", type=int, default=53)
    ap.add_argument("--upstream", default="8.8.8.8")
    args = ap.parse_args()

    DNSRequest.server_ip = args.ip
    DNSRequest.upstream = args.upstream
    ExploitHandler.server_ip = args.ip

    print(f"=== PS5 14.10 WebKit host ===")
    print(f"    HTTP : http://{args.ip}:{args.http_port}/   (serves www/)")
    if not args.no_dns:
        print(f"    DNS  : {args.ip}:{args.dns_port}  upstream={args.upstream}")
        print(f"    Set the PS5 primary DNS to {args.ip}; open User's Guide -> exploit page")
    print(f"    Blocked: *.playstation.net / *.playstation.com / *.sony* (PSN+updates)")
    print(f"    Capture logs: {CAPTURES} (dns_*.log, http_*.log, beacons_*.log)")
    if not args.no_dns and ipaddress.ip_address(args.ip).is_private:
        print("")
        print(f"    NOTE: {args.ip} is a LAN address. Consoles OUTSIDE your LAN")
        print(f"    (Discord testers over the internet) will get a useless A record")
        print(f"    unless the host is port-forwarded AND you pass the PUBLIC IP:")
        print(f"        python server.py --ip <public-ip>")
        print(f"    Forward UDP 53 + TCP 443 to this machine. See")
        print(f"    host/EXTERNAL-HOSTING-GUIDE.md for the VPS and home-NAT paths.")
        print("")

    if not args.no_dns:
        dns = DNSServer(("0.0.0.0", args.dns_port), DNSRequest)
        threading.Thread(target=dns.serve_forever, daemon=True).start()

    httpd = ThreadingHTTPServer(("0.0.0.0", args.http_port), ExploitHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    # HTTPS listener on :443 - the PS5 User's Guide app connects over TLS.
    # Serves the same page; the console may accept a self-signed cert (the
    # app is an embedded WebView) or error out - either way we learn from the
    # [http] logs. Cert lives in cert/ (CN=manuals.playstation.net).
    cert_file = ROOT / "cert" / "cert.pem"
    key_file = ROOT / "cert" / "key.pem"
    https_active = False
    if cert_file.is_file() and key_file.is_file():
        try:
            httpsd = ThreadingHTTPServer(("0.0.0.0", args.https_port), ExploitHandler)
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(certfile=str(cert_file), keyfile=str(key_file))
            httpsd.socket = ctx.wrap_socket(httpsd.socket, server_side=True)
            threading.Thread(target=httpsd.serve_forever, daemon=True).start()
            https_active = True
            print(f"    HTTPS: https://{args.ip}:{args.https_port}/  (TLS shim for the User's Guide)")
        except Exception as e:
            print(f"    HTTPS listener failed ({e}) - is something else on :{args.https_port}?")
    else:
        print(f"    HTTPS: cert not found in cert/ - TLS shim disabled")

    print(f"    Ready. Open the User's Guide on the PS5. Ctrl+C to stop.")
    try:
        while True:
            threading.Event().wait(3600)
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
