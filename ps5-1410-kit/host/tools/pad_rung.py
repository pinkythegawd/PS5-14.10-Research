import sys, re
# pad_rung.py <file> [target=9219] — byte-length law: CRLF, trim removable
# header comment lines if over, pad a filler comment line if under.
path = sys.argv[1]
target = int(sys.argv[2]) if len(sys.argv) > 2 else 9219
raw = open(path, 'rb').read()
text = raw.replace(b'\r\n', b'\n').decode('utf-8')
def crlf_len(t): return len(t.replace('\n', '\r\n').encode('utf-8'))
base = crlf_len(text)
kill = [
  '// recon_report() runs post-verdict and reads stage memory only — zero native',
  '// machinery, so the report cannot fault the chain.',
  '// Read-only discipline: sysctl probes/reads, getuid/sandbox, O_RDONLY opens',
  '// that are never read from. A bad pointer or missing node returns errno,',
  '// never a crash.',
  '// Beacon tags: KRECON-REPORT / KRECON-DONE, flushed per group.',
  '// Contract: payload.js poc_run (re-declared there) calls krecon_build_requests();',
  '// boot.js runs calls=[getpid]+[notify]+recon, rax at RESULT_OFF+i*8, metas 1:1.',
  '// Injection contract: boot.js dynamically re-loads src/poc/payload.js inside',
  '// arw_main, and payload.js\'s poc_run re-declares poc_run — any wrapper here',
  '// would be clobbered. So payload.js\'s own poc_run calls krecon_build_requests()',
  '// (defined below; main.js loads this file before boot.js loads payload.js)',
  '// and appends the recon syscalls to the pivot-pass ROP chain. boot.js then',
  '// executes calls = [getpid] + [notify, ...recon] and stores each call\'s rax',
  '// at RESULT_OFF + i*8. KRECON_METAS[i] describes calls[i] 1:1:',
  '// [pid, skip(notify), ...recon].',
]
lines = text.split('\n')
for rm in kill:
    if base <= target: break
    if rm in lines:
        lines.remove(rm)
        base = crlf_len('\n'.join(lines))
text = '\n'.join(lines)
if base > target:
    print('OVER by %d — trim more comments manually' % (base - target)); sys.exit(1)
need = target - base
if need > 3:
    text = text + '//' + ' ' * (need - 3) + '\n'
out = text.replace('\n', '\r\n').encode('utf-8')
while len(out) > target:
    i = out.rfind(b'//')
    out = out[:i] + out[i:].replace(b' ', b'', 1) if out[i:].startswith(b'// ') else out[:i] + b'//' + out[i+2:]
while len(out) < target:
    i = out.rfind(b'//')
    out = out[:i+2] + b' ' + out[i+2:]
open(path, 'wb').write(out)
print('padded %s to %d (target %d)' % (path, len(out), target))
