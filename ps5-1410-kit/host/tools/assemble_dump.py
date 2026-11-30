#!/usr/bin/env python3
"""Assemble a live 14.10 kernel dump from the /dump/chunk exfil.

Reads the per-chunk JSONL manifest + chunk binaries written by the patched
autoloader host (autoloader/captures/dumpchunks/), verifies every chunk's
sha256, checks sequence continuity, and emits:
  dumps/k1410_live.elf           the assembled image
  dumps/k1410_live.manifest.json base, build string, chunk stats, probe id

Then run the dump law:
  python ps5-1410-kit/host/tools/verify_kernel_dump.py dumps/k1410_live.elf --fw 14.10
"""
import argparse
import hashlib
import json
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chunks-dir', required=True, help='autoloader/captures/dumpchunks')
    ap.add_argument('--prefix', default=None, help='base hex prefix of the dump (default: the only one present)')
    ap.add_argument('--out', default='dumps/k1410_live.elf')
    ap.add_argument('--probe-id', default='unknown')
    args = ap.parse_args()

    manifests = {}
    for name in os.listdir(args.chunks_dir):
        if name.endswith('_manifest.jsonl'):
            base_prefix = name[:-len('_manifest.jsonl')]
            if args.prefix and base_prefix != args.prefix:
                continue
            for line in open(os.path.join(args.chunks_dir, name), encoding='utf-8'):
                record = json.loads(line)
                manifests[base_prefix] = manifests.get(base_prefix, {})
                manifests[base_prefix].setdefault('records', []).append(record)

    if not manifests:
        sys.exit('no dump manifests found')
    if len(manifests) > 1 and not args.prefix:
        sys.exit(f'multiple dump prefixes present: {sorted(manifests)}; pass --prefix')

    prefix = args.prefix or sorted(manifests)[0]
    records = sorted(manifests[prefix]['records'], key=lambda r: r['seq'])
    total = records[0]['total']
    base = records[0]['base']
    print(f'base = {base}, expected chunks = {total}, received = {len(records)}')

    bad = []
    seen = set()
    out = bytearray()
    for record in records:
        seq = record['seq']
        if seq in seen:
            continue
        seen.add(seq)
        path = os.path.join(args.chunks_dir, f'{prefix}_seq{seq:05d}.bin')
        if not os.path.isfile(path):
            bad.append(f'missing chunk file seq {seq}')
            continue
        data = open(path, 'rb').read()
        digest = hashlib.sha256(data).hexdigest()
        if digest != record['sha256']:
            bad.append(f'sha mismatch seq {seq}')
            continue
        out += data
        print(f'  seq {seq:5d} ok ({len(data)} B)')

    missing = [s for s in range(total) if s not in seen]
    if missing:
        bad.append(f'missing {len(missing)} seq(s): first = {missing[:5]}')
    if bad:
        for line in bad:
            print(f'  [!] {line}')
        sys.exit('assembler: verification failed — no output written')

    os.makedirs(os.path.dirname(args.out) or '.', exist_ok=True)
    with open(args.out, 'wb') as fh:
        fh.write(out)
    print(f'wrote {args.out}: {len(out)} bytes')

    manifest = {
        'base': base,
        'size': len(out),
        'chunks': total,
        'probe_id': args.probe_id,
        'sha256': hashlib.sha256(out).hexdigest(),
        'note': 'assembled from live console exfil; verification = verify_kernel_dump.py',
    }
    with open(os.path.splitext(args.out)[0] + '.manifest.json', 'w') as fh:
        json.dump(manifest, fh, indent=1)
    print('manifest written')


if __name__ == '__main__':
    main()
