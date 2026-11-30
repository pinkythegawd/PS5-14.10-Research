"""Public fake DNS for ZigZag Discord testers — standalone, single file.

Run this on any box that owns a public UDP :53 (VPS or port-forwarded home
PC). Testers set their console's primary DNS to this host's public IP.

Answer policy (public-safe by default):
    manuals.playstation.net  -> this host's IP (--ip)   [the chain entry]
    *.playstation.* / *.sony* -> 0.0.0.0                [PSN + updates blocked]
    everything else          -> REFUSED (NO recursion)  [not an open resolver]

The REFUSED default is deliberate: a public DNS that forwards arbitrary
queries becomes an amplification/DDoS relay within hours. If you run this
on a PRIVATE LAN and want full forwarding, pass --forward.

Logging (the point of this host: record everything):
    dns_YYYYMMDD.log   one JSON line per query: time, ip, qname, qtype,
                       action, answer
    --remote-log URL   additionally POST each line as a beacon to the kit
                       host's /beacon/DNS endpoint (plain HTTP :80), so a
                       remote VPS's DNS log lands in the same captures dir
                       as everything else.

Usage:
    sudo python3 fakedns_public.py --ip <PUBLIC-IP> [--port 53] [--forward]
        [--remote-log http://127.0.0.1:80/beacon/DNS]
"""
import argparse
import datetime
import ipaddress
import json
import os
import socket
import socketserver
import struct
import threading
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
CAPTURES = os.path.join(BASE, "captures")

HIJACK = "manuals.playstation.net"
BLOCK_SUFFIXES = (
    ".playstation.net", ".playstation.com", ".playstation.org",
    ".sonyentertainmentnet.com", ".sony.com", ".sony.net",
    ".sonyinteractive.com", ".sce.net", ".psn.com", ".playstation",
)

def now():
    return datetime.datetime.now().isoformat(timespec="seconds")

def capture_log(entry):
    try:
        fname = datetime.datetime.now().strftime("dns_%Y%m%d.log")
        with open(os.path.join(CAPTURES, fname), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass

class RemoteLog:
    """Batch DNS lines and POST them to the kit host's beacon endpoint."""

    def __init__(self, url, interval=5.0):
        self.url = url
        self.interval = interval
        self.buf = []
        self.lock = threading.Lock()
        threading.Thread(target=self._loop, daemon=True).start()

    def add(self, entry):
        with self.lock:
            self.buf.append(entry)

    def _loop(self):
        while True:
            time.sleep(self.interval)
            with self.lock:
                if not self.buf:
                    continue
                batch, self.buf = self.buf[:], []
            try:
                body = "\n".join(json.dumps(e) for e in batch).encode("utf-8")
                req = urllib.request.Request(
                    self.url, data=body, method="POST",
                    headers={"Content-Type": "text/plain"})
                urllib.request.urlopen(req, timeout=4)
            except Exception:
                pass

def parse_name(data, offset, depth=0):
    if depth > 16:
        raise ValueError("pointer loop")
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
            sub, _ = parse_name(data, ptr, depth + 1)
            labels.extend(sub)
            return ".".join(labels), offset + 2
        offset += 1
        if offset + length > len(data):
            break
        labels.append(data[offset:offset + length].decode("ascii", "replace"))
        offset += length
    return ".".join(labels), offset

def build_response(query, answers, rcode=0, aa=True):
    tid = query[:2]
    flags = struct.pack("!H", (0x8580 if aa else 0x8180) if rcode == 0 else 0x8183)
    header = tid + flags + struct.pack("!HHHH", 1, len(answers), 0, 0)
    body = b""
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
        body += b"\xc0\x0c" + struct.pack("!HHIH", rtype, 1, ttl, len(rdata)) + rdata
    return header + body

class PublicDNSHandler(socketserver.BaseRequestHandler):
    server_ip = "0.0.0.0"
    forward_unmatched = False
    remote = None
    rate = {}
    rate_lock = threading.Lock()
    RATE_WINDOW = 10.0
    RATE_MAX = 40          # queries per IP per window; abuse guard

    def handle(self):
        data, sock = self.request
        ip = self.client_address[0]
        try:
            qname, offset = parse_name(data, 12)
        except Exception:
            return
        qtype = struct.unpack("!H", data[offset:offset + 2])[0] if len(data) >= offset + 4 else 1
        q = qname.lower().rstrip(".")

        # abuse guard: per-IP sliding window
        t = time.monotonic()
        with self.rate_lock:
            hits = [x for x in self.rate.get(ip, []) if t - x < self.RATE_WINDOW]
            if len(hits) >= self.RATE_MAX:
                self.rate[ip] = hits
                return                      # drop silently
            hits.append(t)
            self.rate[ip] = hits

        if q in (HIJACK,) or q.endswith("." + HIJACK):
            action, answer = "self", self.server_ip
            resp = self.build_a(data, self.server_ip, ttl=300) if qtype != 28 else self.empty(data)
        elif any(q.endswith(s) or q == s.strip(".") for s in BLOCK_SUFFIXES):
            action, answer = "block", "0.0.0.0"
            resp = self.build_a(data, "0.0.0.0", ttl=30) if qtype != 28 else self.empty(data)
        elif self.forward_unmatched:
            action, answer = "forward", "upstream"
            resp = self.forward(data)
        else:
            action, answer = "refuse", "REFUSED"
            resp = build_response(data, [], rcode=5)   # REFUSED

        entry = {"time": now(), "ip": ip, "qname": q, "qtype": qtype,
                 "action": action, "answer": answer}
        capture_log(entry)
        if self.remote:
            self.remote.add(entry)
        try:
            sock.sendto(resp, self.client_address)
        except Exception:
            pass

    def build_a(self, query, ip, ttl):
        return build_response(query, [(query and "", 1, ttl, socket.inet_aton(ip))])

    @staticmethod
    def empty(query):
        return build_response(query, [])

    @staticmethod
    def forward(data):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as up:
                up.settimeout(4)
                up.sendto(data, ("8.8.8.8", 53))
                return up.recvfrom(4096)[0]
        except Exception:
            return build_response(data, [], rcode=2)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ip", required=True, help="PUBLIC IP handed out for manuals.playstation.net")
    ap.add_argument("--port", type=int, default=53)
    ap.add_argument("--forward", action="store_true",
                    help="forward unmatched queries upstream (LAN use only!)")
    ap.add_argument("--remote-log", default=os.environ.get("PS5_DNS_REMOTE_LOG", ""),
                    help="POST each query as a beacon to this URL (kit host /beacon/DNS)")
    args = ap.parse_args()

    if ipaddress.ip_address(args.ip).is_private:
        print("[warn] %s is a LAN address - internet testers cannot use it" % args.ip)
        print("[warn] pass the PUBLIC IP (router WAN / VPS IP)")

    PublicDNSHandler.server_ip = args.ip
    PublicDNSHandler.forward_unmatched = args.forward
    PublicDNSHandler.remote = RemoteLog(args.remote_log) if args.remote_log else None

    srv = socketserver.ThreadingUDPServer(("0.0.0.0", args.port), PublicDNSHandler)
    srv.daemon_threads = True
    print("[fakedns-public] UDP %d  ip=%s  forward=%s  remote-log=%s"
          % (args.port, args.ip, args.forward, bool(args.remote_log)), flush=True)
    print("[fakedns-public] policy: %s -> self | *.playstation/*.*sony* -> 0.0.0.0 | rest -> %s"
          % (HIJACK, "upstream" if args.forward else "REFUSED"), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
