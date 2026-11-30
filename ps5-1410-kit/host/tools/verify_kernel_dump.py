#!/usr/bin/env python3
"""Verify a candidate PS5 kernel dump against the project's dump law.

Law: no kernel-offset work happens on an unverified dump. Verification =
1. build string: the file must contain the kernel's own build string
   (`r230171/releases/14.10 ...` for 14.10, etc.) — KRECON read it live
   from kernel memory on a retail console, so it is ground truth.
2. layout: parse the ELF program headers (or accept explicit bases for
   flat segment files) and report text/rodata/data ranges.
3. offset probes: report the bytes at the staged four-write flag location
   (DATA_BASE + 0x0DA4064) and ALLPROC (DATA_BASE + 0x28D9EA0) so the
   SDK 14.x shared block can be confirmed or refuted per firmware.

Usage:
  python verify_kernel_dump.py <file.elf|file.bin> [--fw 14.10] [--data-base 0x...]
  python verify_kernel_dump.py k1422_text_rx.bin k1422_rodata.bin k1422_data_rw.bin
"""
import argparse
import struct
import sys

BUILD_STRINGS = {
    '14.10': b'r230171/releases/14.10 Sep 28 2026 02:18:33',
    '14.22': b'r230580/releases/14.22 Oct 27 2026 02:17:44',
}

KNOWN = {
    '14.10': {
        'text_base': None,
        'data_base': None,
        'secflags_off': 0x0DA4064,
        'allproc_off': 0x28D9EA0,
        'target_id_off': 0x9,
        'qa_off': 0x24,
        'utoken_off': 0x8C,
    },
    '14.22': {
        'text_base': 0xffffffff80210000,
        'data_base': 0xffffffff81c95000,
        'secflags_off': 0x0DA4064,
        'allproc_off': 0x28D9EA0,
    },
}


def load_parts(paths):
    """Return list of (vaddr_or_None, data) for the given files."""
    parts = []
    for path in paths:
        data = open(path, 'rb').read()
        if data[:4] == b'\x7fELF':
            parts += elf_segments(data, path)
        else:
            parts.append((None, data, path))
    return parts


def elf_segments(data, path):
    """Parse ELF64 program headers -> [(vaddr, segdata, segname)]."""
    if data[4] != 2:
        sys.exit(f'{path}: not ELF64')
    e_phoff = struct.unpack_from('<Q', data, 0x20)[0]
    e_phentsize, e_phnum = struct.unpack_from('<HH', data, 0x36)
    segs = []
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, p_flags = struct.unpack_from('<II', data, off)
        p_offset, p_vaddr, _pa, p_filesz, p_memsz = struct.unpack_from('<QQQQQ', data, off + 8)
        if p_type != 1:  # PT_LOAD
            continue
        name = {5: 'text(RX)', 4: 'ro(RO)', 6: 'data(RW)', 7: 'rwx'}.get(p_flags & 7, f'flags{p_flags & 7}')
        segs.append((p_vaddr, data[p_offset:p_offset + p_filesz], f'{path}:{name}@0x{p_vaddr:x}'))
    return segs


def find_build_string(parts):
    hits = []
    for fw, needle in BUILD_STRINGS.items():
        for vaddr, data, name in parts:
            at = data.find(needle)
            if at >= 0:
                hits.append((fw, name, vaddr, at))
    return hits


def probe_offset(parts, vaddr):
    for base, data, name in parts:
        if base is None:
            continue
        if base <= vaddr < base + len(data):
            at = vaddr - base
            return data[at:at + 16], name
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--fw', default=None, help='expected firmware (14.10)')
    ap.add_argument('--data-base', type=lambda x: int(x, 0), default=None,
                    help='virtual address of the data segment start for flat files')
    args = ap.parse_args()

    parts = load_parts(args.files)
    flat = [p for p in parts if p[0] is None]
    if args.data_base and flat:
        # convention: the LAST flat file is the data segment (starts at DATA_BASE)
        last = flat[-1]
        parts = [(args.data_base if p is last else p[0], p[1], p[2]) for p in parts]
        print(f'[*] --data-base 0x{args.data_base:x} assigned to {last[2]}')
    elif flat and args.data_base is None and len(parts) > 1:
        print('[!] flat file(s) without --data-base: offset probes limited to string search')

    print('=== segments ===')
    for vaddr, data, name in parts:
        size = len(data)
        print(f'  {name:60s} size=0x{size:x} ({size / 1048576:.1f} MiB)')

    print('=== build string ===')
    hits = find_build_string(parts)
    if not hits:
        print('  NO build string found — dump CANNOT be verified. REFUSE per law.')
        return 1
    verdict_fw = None
    for fw, name, vaddr, at in hits:
        where = f'VA 0x{vaddr + at:x}' if vaddr is not None else 'flat file'
        print(f'  MATCH {fw}: "{BUILD_STRINGS[fw].decode()}" in {name} ({where})')
        verdict_fw = fw
    if args.fw and verdict_fw != args.fw:
        print(f'  MISMATCH: expected {args.fw}, found {verdict_fw}. REFUSE per law.')
        return 1

    known = KNOWN.get(verdict_fw, KNOWN['14.10'])
    data_base = args.data_base or known.get('data_base')
    print(f'=== offset probes (fw {verdict_fw}, DATA_BASE = 0x{data_base:x}) ===' if data_base
          else '=== offset probes (need --data-base for flat files) ===')

    if data_base:
        for label, off in [('SECURITY_FLAGS (four-write flag)', known['secflags_off']),
                           ('ALLPROC', known['allproc_off'])]:
            chunk, where = probe_offset(parts, data_base + off)
            if chunk is None:
                print(f'  {label} @ +0x{off:x}: NOT COVERED by provided segments')
            else:
                nonzer = sum(1 for b in chunk if b)
                print(f'  {label} @ +0x{off:x}: {chunk.hex()} ({nonzer}/16 nonzero) in {where}')
                if label.startswith('ALLPROC'):
                    q = struct.unpack_from('<Q', chunk)[0]
                    plausible = 0xffff800000000000 <= q < 0xfffffe0000000000 or 0x1_0000_0000 <= q
                    print(f'    as qword: 0x{q:016x} -> {"plausible pointer" if plausible else "NOT a pointer (SDK block likely wrong for this FW)" if q == 0 else "heap-ish?"}')
                else:
                    print(f'    {"NONZERO — SDK location carries data here" if nonzer else "ALL ZERO — SDK flag offset likely WRONG for this FW"}')

    print('=== verdict ===')
    print(f'  fw: {verdict_fw} (build-string verified)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
