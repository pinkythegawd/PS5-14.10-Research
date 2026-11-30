#!/usr/bin/env python3
"""zetaHEN: portable replacement for `stat -c %s f > f.lzma.size` + `lzma -f -9 f`.

Writes <input>.lzma (LZMA-alone format, the header the unpacker's LzmaDec
expects: 5 property bytes + 8 size bytes) and <input>.lzma.size (original size).
Usage: python lzma_pack.py <input-file>
"""
import lzma
import os
import sys

def main() -> int:
    if len(sys.argv) != 2:
        print("usage: lzma_pack.py <input-file>")
        return 1
    src = sys.argv[1]
    with open(src, "rb") as f:
        data = f.read()
    # FORMAT_ALONE == `lzma` CLI output format (alone header with known size)
    packed = lzma.compress(data, format=lzma.FORMAT_ALONE, preset=9 | lzma.PRESET_EXTREME)
    with open(src + ".lzma", "wb") as f:
        f.write(packed)
    with open(src + ".lzma.size", "w") as f:
        f.write(str(len(data)))
    print(f"lzma_pack: {len(data)} -> {len(packed)} bytes ({os.path.basename(src)}.lzma)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
