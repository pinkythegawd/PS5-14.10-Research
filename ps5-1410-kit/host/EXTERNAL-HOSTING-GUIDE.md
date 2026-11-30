# External hosting guide — Discord testers

Two ways to make the chain reachable for testers outside your LAN. Both run
`galberik_host.py` (the modified Galberik host: chain + zetaHEN loader +
full capture) — every DNS query, page hit and beacon is persisted into
`host/captures/` as JSON lines.

## The public fake DNS: `fakedns_public.py`

Standalone, single-file public DNS responder for a box that owns a public
UDP :53 (VPS or port-forwarded home PC):

```sh
sudo python3 fakedns_public.py --ip <PUBLIC-IP>
sudo python3 fakedns_public.py --ip <PUBLIC-IP> --remote-log http://127.0.0.1:80/beacon/DNS
```

Policy (public-safe by default):

| Query | Answer |
|---|---|
| `manuals.playstation.net` | this host's IP (`--ip`) — the chain entry |
| `*.playstation.* / *.sony*` | `0.0.0.0` (PSN + updates blocked) |
| everything else | **REFUSED — no recursion** |

The REFUSED default is deliberate: a public DNS that forwards arbitrary
queries becomes a DDoS amplification relay within hours. Only pass
`--forward` on a private LAN. Also built in: per-IP rate limiting
(40 queries/10s window, excess dropped silently).

`--remote-log` POSTs every query (batched every 5 s) to the kit host's
`/beacon/DNS` endpoint, so a remote VPS's DNS log lands in the SAME
`captures/beacons_*.log` as the chain beacons — read both from one place.

Testers' consoles: while the exploit DNS is configured, the console's
general internet is limited by design (PSN blocked, everything else
refused). Tell testers to set DNS back to Automatic after testing.

## What the tester does (Discord blurb — paste this)

```
PS5 EXPLOIT TEST — 14.00 / 14.10

1. Settings → Network → Set Up Internet Connection → your network →
   Advanced Settings → DNS Settings: Manual
     Primary DNS  : <HOST IP>
     Secondary DNS: 0.0.0.0
2. Do NOT run a connection test until asked. Skip it if prompted.
3. Settings → User's Guide / Helpful Info — the page loads from the host.
4. Accept the certificate warning if asked (once).
5. Press the STAGE 6 button (Galberik Userland).
6. Success = the console shows a system notification
   "Galberik Userland" AND the page prints VERDICT <pid>.
7. Report: the final VERDICT line + which button you pressed + your
   firmware version. If it failed: copy the last ~10 lines on screen.
```

## Option A — your own PC, port-forwarded

1. Find your **public** IP (whatismyipaddress.com or `curl -4 ifconfig.me`).
2. Router: forward **UDP 53** and **TCP 443** and **TCP 80** to this PC's
   LAN IP. (TCP 80 = the zetaHEN daemon pull port — needed later, forward it
   now so you never have to touch the router again.)
3. Run: `python galberik_host.py --ip <PUBLIC-IP>`
   (the `--ip` value is what the fake DNS hands the console — it must be
   the public one, not the LAN one; the host prints a reminder if you forget).
4. Windows firewall: allow inbound UDP 53, TCP 443, TCP 80 for python.
5. Caveats: some ISPs block inbound port 53 or you may be behind CGNAT
   (test: does the public IP match the WAN IP on the router page? If not →
   Option B).

## Option B — cheap VPS (recommended for testers)

1. Any small Linux VPS (Debian/Ubuntu, ~$5/mo). Open ports in the provider
   firewall: UDP 53, TCP 443, TCP 80.
2. On the VPS:
   ```sh
   sudo apt install -y python3 openssl
   # copy the ps5-1410-kit/host/ folder over (scp/sftp), then:
   cd host
   python3 galberik_host.py --ip <VPS-PUBLIC-IP>
   ```
   The host regenerates what it needs; only `cert/cert.pem` + `cert/key.pem`
   should be copied along (or it can use the vendored fallback cert — then
   every tester accepts a shared self-signed cert, which is fine here).
3. Persist it with systemd:
   ```ini
   # /etc/systemd/system/zigzag-host.service
   [Unit]
   Description=ZigZag PS5 host (galberik + zetaHEN loader)
   After=network.target
   [Service]
   WorkingDirectory=/opt/zigzag/host
   ExecStart=/usr/bin/python3 galberik_host.py --ip <VPS-PUBLIC-IP>
   Restart=always
   [Install]
   WantedBy=multi-user.target
   ```
   `sudo systemctl enable --now zigzag-host`
4. Speed: a tiny VPS is enough — the chain is ~700 KB of scripts; beacons
   are a few KB each.

## What gets recorded (host/captures/, JSON lines)

| File | Contents | One entry per |
|---|---|---|
| `dns_YYYYMMDD.log` | every fake-DNS line: matches, hijacks, forwards, errors | DNS query |
| `http_YYYYMMDD.log` | every page hit: method, path, **UA (contains the console's firmware string)** | HTTP request |
| `beacons_YYYYMMDD.log` | chain beacons: `VERDICT`, `LOG`, `SETTER_RETURN`, `PIVOT_POST`, `POC`, `STAGE_STOP` — same schema as server.py | beacon |
| `payload_*.log` | every payload ELF/bin a console daemon pulls | payload fetch |
| `dump_*.log` | POSTed dumps (a.bin / T_*.bin) | dump upload |

Parsing one tester's session:
```sh
grep '"ip": "<TESTER-IP>"' captures/beacons_2026MMDD.log
```

## Two hosts, one job

* `server.py` — the kit's hardened host (PSN blocking + JSON capture + STAGE
  buttons + probes). Use this for your own console on the LAN.
* `galberik_host.py` — the modified Galberik host (chain + zetaHEN loader +
  capture). Use this for external testers — single file, no kit state.

Both write identical `beacons_*.log` schema, so your analysis scripts work
on either.

## Safety notes

* The console's PSN/update domains are blocked by the fake DNS in both
  hosts (no auto-updates while testing).
* Run on hardware/networks you own; hosting this publicly exposes a plain
  HTTPS host that serves exploit code to anyone who asks — that is the
  point, but don't reuse your personal TLS certs on the public box.
