#!/usr/bin/env python
"""Scan a PS5 kernel data segment for security_flags-struct candidates.
Layout: u32 flags @+0, u8 target_id @+9 (0x82 testkit / 0x83 CEX),
then qa_flags(u32) / utoken(u8) fields. CEX retail dumps show 0x83."""
import struct, sys, json

def scan(data, data_base):
    hits = []
    n = len(data)
    for off in range(0, n - 16):
        tid = data[off + 9]
        if tid not in (0x82, 0x83):
            continue
        flags = struct.unpack_from('<I', data, off)[0]
        if flags > 0xFFFF:
            continue
        qa = struct.unpack_from('<I', data, off + 12)[0] if off + 16 <= n else 0
        utk = data[off + 16] if off + 17 <= n else 0
        # retail expectation: qa/utoken zeroed, some zero context nearby
        if qa != 0 or utk != 0:
            continue
        zero_ctx = sum(1 for i in range(-8, 32) if 0 <= off + i < n and data[off + i] == 0)
        if zero_ctx < 28:
            continue
        hits.append({'file_off': off, 'va': data_base + off, 'flags': flags,
                     'target_id': hex(tid), 'qa': qa, 'utoken': utk, 'zero_ctx': zero_ctx})
    return hits

if __name__ == '__main__':
    blob, base = sys.argv[1], int(sys.argv[2], 16)
    data = open(blob, 'rb').read()
    hits = scan(data, base)
    print(f'{blob}: {len(hits)} candidates')
    for h in hits[:40]:
        print(json.dumps(h))
