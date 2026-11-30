# ZigZag — PS5 14.00 & 14.10 Jailbreak
### by the Ziggy PS5 Community

> **ZigZag: zig when Sony zags.**

Ready-to-post announcement below the line — copy from `---` down.

---

## 🚀 INTRODUCING: ZigZag — the PS5 14.00 & 14.10 jailbreak project

Built for the community, by the community — **Ziggy PS5 Community on Discord
and by the only one MikePinku known as pinkythegawd on GitHub**.

ZigZag is a full WebKit exploit chain for PS5 firmware **14.00 and 14.10**,
delivered straight through the console's own User's Guide — no Lua loader,
no save games, no host-side tricks you can't audit. Everything runs from a
plain web page on your local network.

## ✅ What's already working (verified on live retail consoles)

- **WebKit FontFace UAF leak** — confirmed live on firmware 14.10
  (WebKit 605.1.15), with a reliable reclaim lane and repeatable hits
- **Full bidirectional read/write inside WebContent** (the browser process) —
  arbitrary memory read AND write, reproduced and confirmed on console
- **A brand-new read oracle** (`fonts.check` primitive) — byte-granular,
  addressable memory reads discovered and cracked live on 14.10 during
  calibration sessions. Original research, documented beacon by beacon.
- **Exploit host with DNS hijack** — blocks PSN and update servers while the
  page is up, serves over HTTP + HTTPS so the User's Guide accepts it
- **zetaHEN v0.1.0** — the payload homebrew enabler for 14.00/14.10, built
  and CI-ready

## 📊 Project status: ~55%

| Component | Status |
|---|---|
| Host server + DNS + HTTPS delivery | 🟩 95% |
| Stage 1 — WebKit leak | 🟩 100% |
| Stage 2 — WebContent R/W | 🟩 100% |
| Read oracle (arbitrary-read escalation) | 🟨 70% |
| WebProcess base hunt | 🟧 10% |
| Kernel read/write (14.00/14.10) | 🟥 5% — needs kernel dump |
| zetaHEN daemon + shell UI | 🟨 70% — offsets pending dump |
| Debug settings ELF / kernel dumper | 🟨 80% |

## 🧪 Testers wanted

We're onboarding a small circle of Discord testers. Each console that runs
the chain hardens our verified offsets for 14.00 and 14.10. If you're on
14.00 or 14.10 and want in — watch this space.

## 📜 The fine print

- Offline-friendly: the host runs on your own PC; the console never needs
  the internet beyond your LAN
- Verified-offsets-or-refuse policy: no blind kernel writes, ever
- Research builds are beacon-instrumented so every crash teaches us something

*ZigZag — built with 💜 by the Ziggy PS5 Community and MikePinku
(pinkythegawd on GitHub).*
