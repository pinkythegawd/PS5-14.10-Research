# PS5 14.10 debug-settings payload ELF (skeleton)

**Status: skeleton for the next milestone.** This is the ELF that will host the
jailbreak of the debug settings after the WebKit stage-2 chain delivers
userland code execution. It is written against the open
[ps5-payload-sdk](https://github.com/ps5-payload-dev/sdk) toolchain
(`ps5-payload-clang`, the `payload` ELF flavor used by `elfldr` / etaHEN).
Nothing here is claimed working on device yet; the security/libc patch offsets
must be taken from a 14.10 calibration dump (see `docs/KERNEL_OFFSETS_14_10_SDK_V045.md`
in the research tree).

## Build

```sh
# one-time toolchain (docker)
docker pull ghcr.io/ps5-payload-dev/sdk:latest
# or install locally per that repo's README

make          # produces payload.elf
```

Deliver to the console after stage 2 by serving it from `../host/www/payload/`
and fetching it from the WebProcess, or via the existing
`artifacts/pup14/deployed-elfldr-ps5-1360.elf` elfldr lane.

## What this ELF will do (design)

1. `debug_settings_enable()` - patch the shellUI-facing policy switches so
   Settings shows the Debug menu (same patch family as etaHEN debug settings
   enabler; offsets to be filled from the 14.10 calibration dump).
2. `kernel_dump()` - after kernel R/W is established, dump kernel text+data:
   - resolve kernel base (fault-code oracle route, `docs/FAULT_CODE_ORACLE_14_10.md`)
   - read via the established primitive, chunked to `host` over HTTP POST
     (`/beacon/KDUMP`), or write to `/data` for USB extraction.
3. `integrity()` - verify patch results and beacon a report so the host page
   shows a green/red status.
