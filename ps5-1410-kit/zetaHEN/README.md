# zetaHEN

![zetaHEN](zetaHEN-icon.svg)

*(icon master is `zetaHEN-icon.svg`; rasterize with `magick zetaHEN-icon.svg zetaHEN-icon.png` or any SVG converter — the icon shows a glowing ζ glyph on the PS5 dark tile, credited to the Ziggy PS5 Community and MikePinku.)*

**zetaHEN** is a fork of [etaHEN](https://github.com/etaHEN/etaHEN) built for
players: smoother, more stable, and packed with more functionality.

* **By:** the Ziggy PS5 Community on Discord and **MikePinku** (aka
  `pinkythegawd` on GitHub)
* **License:** GPLv3, inherited from etaHEN (`LICENSE`). All upstream etaHEN
  code remains GPL v3 — this fork keeps that license and credits upstream.
* **Target firmware:** 14.00 / 14.10 (plus every firmware etaHEN already
  supports, inherited unchanged)

## Why zetaHEN

etaHEN is the strongest homebrew enabler on the PS5. zetaHEN keeps everything
and is rebuilt around three promises:

1. **Smoother** — zero-wait boot: Toolbox opens automatically after load,
   instant payload hot-swap from the local web host (this kit), no reboots
   needed for payload updates.
2. **More stable** — daemon watchdog with auto-restart (extends etaHEN's own
   util-daemon restart to the main daemon), crash-report channel straight to
   the kit host page, and per-firmware verified offsets refused rather than
   guessed.
3. **More functionality for gamers** — see the roadmap.

## zetaHEN roadmap (deltas over etaHEN)

All modules below are scaffolded in `source/daemon/source/` (auto-compiled;
boot order + fail-soft in `zetahen_features.c`, hooked into `main()`).

| Module | File | Status |
|---|---|---|
| One-click load from the local kit host | `zetahen_host_loader.c` | scaffolded, functional fetch |
| Auto-open Toolbox after load | inherited toggle | default-on config |
| Trainer / cheat engine + per-title DB from host | `zeta_trainer.c` | DB loader ready; scanner needs process-attach wiring |
| Game profiles (one tap: game + trainer + overlay) | `zeta_profiles.c` | scaffolded |
| Controller remap + turbo/rapid-fire macros | `zeta_macros.c` | transform logic in; profile loading TODO |
| Save-game manager (USB backup/restore, auto-backup) | `zeta_savemgr.c` | scaffolded |
| Quick Resume (relaunch last game on wake) | `zeta_quickresume.c` | scaffolded |
| Latency mode (VRR/CEC/suspend bundle) | `zeta_latency.c` | scaffolded |
| HUD widgets (battery/temp/ping on overlay) | `zeta_hud.c` | scaffolded |
| Auto-updates (self + plugins + cheat DB) | `zeta_updates.c` | scaffolded, queue.json live on host |
| Crash reports → host page | `zeta_crashreport.c` | POST wired (host beacon captures it) |
| Web file manager | `zeta_filemgr.c` + `host/www/zeta/filemgr.html` | path-jail done; API handlers TODO |
| Remote Play one-click (Chiaki) + bitrate unlock | `zeta_chiaki.c` | scaffolded |
| PSN-block status widget | `zeta_updateblock.c` | scaffolded, polls host `/status` |
| Toolbox multi-language | `zeta_i18n.c` | string-table skeleton |
| Settings sync (USB + host presets) | `zeta_settings_sync.c` | scaffolded |
| Expanded plugin API | `zeta_plugin_api.h` | opcodes + registration magic defined |
| FPS counter + overlay | inherited (`fps_elf`) | inherited, tuning TODO |
| Debug Settings enablement (four-write recipe, 14.10 `DATA_BASE+0x0DA4064`) | `zetahen_kernel_flags.c` | ready, gated on kernel R/W |
| Daemon watchdog + self-restart | `zetahen_features.c` fail-soft | per-module disable done |
| Verified-offset safety | `zetahen_kernel_flags.c` | refuses unverified offsets |
| Everything from etaHEN (FTP, plugins, HDD, Rest Mode, overlay, webMAN games, ...) | upstream | inherited |

## Build

Same toolchain as etaHEN: the [ps5-payload-sdk](https://github.com/ps5-payload-dev/sdk)
(`PS5_PAYLOAD_SDK` env var) and clang.

```sh
cd source
./ps5_cmake.sh          # configures per firmware (V_FW)
cmake --build build     # outputs to source/bin/
```

`V_FW` selects the firmware build (etaHEN convention, kept). For the 14.00/14.10
layer see `1400_1410/README.md`.

## Credits

* **etaHEN** by LightningMods and contributors — GPLv3, the foundation of this fork
* **zetaHEN** by the **Ziggy PS5 Community on Discord** and **MikePinku**
  (`pinkythegawd` on GitHub)
* Kernel research behind the 14.00/14.10 layer: this repository's contributors
  (`../../CONTRIBUTORS.md`)

GPLv3 note: since zetaHEN derives from etaHEN's GPL source, zetaHEN releases
must also ship their source under GPLv3. Keep this folder public.
