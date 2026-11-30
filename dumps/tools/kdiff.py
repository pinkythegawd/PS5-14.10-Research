#!/usr/bin/env python
"""Cross-firmware kernel diff via string anchors.
Usage: kdiff.py <fwA_data.bin> <baseA_hex> <fwB_data.bin> <baseB_hex> [out.json]
Finds distinctive strings present in both data segments, then reports each
string's offset in A and B -> an offset-correction map for structures near
known anchors (e.g. security_flags)."""
import struct, re, json, sys

def anchors(data, min_len=8):
    out = {}
    for m in re.finditer(rb'[\x20-\x7e]{%d,}' % min_len, data):
        s = m.group()
        if s not in out: out[s] = m.start()
    return out

def main():
    a, ba, b, bb = open(sys.argv[1],'rb').read(), int(sys.argv[2],16), open(sys.argv[3],'rb').read(), int(sys.argv[4],16)
    A, B = anchors(a), anchors(b)
    common = set(A) & set(B)
    print(f'A: {len(A)} anchors, B: {len(B)} anchors, common: {len(common)}')
    rows = []
    for s in sorted(common):
        rows.append({'str': s.decode(), 'off_a': A[s], 'va_a': ba + A[s], 'off_b': B[s], 'va_b': bb + B[s]})
    # offset-shift histogram: which shift dominates => global data-layout delta
    from collections import Counter
    shifts = Counter(r['off_b'] - r['off_a'] for r in rows)
    print('top offset shifts (B-A):', shifts.most_common(8))
    if len(sys.argv) > 5:
        json.dump({'common': rows, 'top_shifts': [[k, v] for k, v in shifts.most_common(16)]},
                  open(sys.argv[5], 'w'), indent=1)
        print('wrote', sys.argv[5])
    for r in rows[:10]:
        print(f"  {r['str'][:40]!r} A@{r['off_a']:#x} B@{r['off_b']:#x}")

main()
