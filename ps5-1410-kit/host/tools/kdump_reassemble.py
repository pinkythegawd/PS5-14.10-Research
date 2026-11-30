#!/usr/bin/env python
"""Reassemble a kernel dump from beacon-log KDUMP chunks.
Usage: kdump_reassemble.py <captures/beacons_YYYYMMDD.log> <out.bin> [expected_chunks]
Chunks: POST /beacon/KDUMP-<n> with raw body (<=32 KiB), zero-based index."""
import json, sys

def main():
    log, out = sys.argv[1], sys.argv[2]
    expect = int(sys.argv[3]) if len(sys.argv) > 3 else None
    chunks = {}
    with open(log, encoding='utf-8', errors='replace') as f:
        for line in f:
            try: j = json.loads(line)
            except Exception: continue
            m = j.get('marker', '')
            if not m.startswith('KDUMP-'): continue
            try: idx = int(m[6:])
            except ValueError: continue
            body = j.get('body', '')
            chunks[idx] = body
    if not chunks:
        print('no KDUMP chunks in log'); return 1
    hi = max(chunks)
    print(f'chunks: {len(chunks)}, highest index: {hi}')
    missing = [i for i in range(hi + 1) if i not in chunks]
    if missing: print('MISSING chunk indices:', missing[:20])
    blob = b''.join(chunks.get(i, b'') for i in range(hi + 1))
    # bodies are decoded as text with errors=replace; re-encode losslessly is impossible
    # -> prefer latin-1 roundtrip if the sender used it; warn otherwise
    try:
        data = blob.encode('latin-1')
    except UnicodeEncodeError as e:
        print('WARNING: non-latin1 bytes lost in log decode; dump may be corrupt:', e)
        data = blob.encode('utf-8', 'replace')
    open(out, 'wb').write(data)
    print(f'wrote {out}: {len(data)} bytes ({len(data)/1024/1024:.1f} MiB)')
    return 0

sys.exit(main())
