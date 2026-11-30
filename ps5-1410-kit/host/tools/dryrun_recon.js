#!/usr/bin/env node
'use strict';
// Gate Zero dry run (brief 4 section 4): execute kernel_recon.js under node
// with mocked targets and assert no TDZ, every window offset in bounds, the
// slot count <= 107, the report serialises to valid JSON under 6KB, and the
// regime machinery holds. Fails the build (exit 1) if any assert trips.
// Zero console cost. Usage: node host/tools/dryrun_recon.js [path-to-rung]

const fs = require('fs');
const vm = require('vm');
const path = require('path');

const rungPath = process.argv[2] || path.join(__dirname, '..', 'www', 'galberik', 'document', 'en', 'ps5', 'src', 'poc', 'kernel_recon.js');
const src = fs.readFileSync(rungPath, 'utf8');
const failures = [];
const strict = process.env.DRYRUN_STRICT !== '0'; // variants relax the caps assert
const check = (ok, label) => {
  console.log((ok ? '  ok  ' : '  FAIL') + ' ' + label);
  if (!ok) failures.push(label);
};

// ---- static TDZ scan: a const/let identifier used before its decl line.
// String literals, comments and property accesses are stripped; function
// parameters are excluded (no TDZ class); bare identifiers only.
(function staticTdzScan() {
  const lines = src.replace(/\r\n/g, '\n').split('\n');
  const strip = (l) => l.replace(/'[^'\n]*'/g, "''").replace(/"[^"\n]*"/g, '""').replace(/\/\/.*$/, '');
  const decls = new Map();
  const params = new Set();
  lines.forEach((l, i) => {
    const m = l.match(/^\s*(?:const|let)\s+([A-Za-z_$][\w$]*)/);
    if (m && !decls.has(m[1])) decls.set(m[1], i);
    for (const pm of l.matchAll(/function\s*[A-Za-z_$]*\(([^)]*)\)/g)) {
      pm[1].split(',').forEach((x) => {
        const n = x.trim().split(/\s+/)[0];
        if (/^[A-Za-z_$][\w$]*$/.test(n)) params.add(n);
      });
    }
  });
  const bad = [];
  lines.forEach((l, i) => {
    if (/^\s*(?:const|let)\s/.test(l)) return;
    const code = strip(l);
    for (const [name, declLine] of decls) {
      if (i < declLine && !params.has(name) && new RegExp('(?<![\\w$.])' + name + '(?![\\w$])').test(code)) {
        bad.push(name + ' used line ' + (i + 1) + ' < decl ' + (declLine + 1));
      }
    }
  });
  check(bad.length === 0, 'static TDZ scan' + (bad.length ? ' -> ' + bad.join('; ') : ''));
})();

// ---- sandbox
const BACKING = 0x1000000000;
const STAGE_SIZE = 0x10000;
const RESULT_OFF = 0xc000;
const CHAIN_SENTINEL_LO = 0xdeadbeef;
const CHAIN_SENTINEL_HI = 0xdeadbeef;
const stageBuf = new ArrayBuffer(STAGE_SIZE);
const stageView = new DataView(stageBuf);
let bump = 0x100;
const SYSCALL = { read: 3, write: 4, open: 5, close: 6, getpid: 20, getuid: 24, pipe: 42, socket: 97, fstat: 189, sigaction: 416, sysctl: 202, rtprio_thread: 466, cpuset_getaffinity: 487, is_in_sandbox: 585 };

const sandbox = {
  SYSCALL,
  TextEncoder,
  JSON,
  BigInt,
  Number,
  String,
  Array,
  Math,
  Object,
  Promise,
  console,
  RESULT_OFF,
  CHAIN_SENTINEL_LO,
  CHAIN_SENTINEL_HI,
  native_context: {
    stage: { backing: BACKING },
    targets: { syscall_wrapper: 0x800001000, errno_fn: 0x800002000, libc_strerror: 0x800003000, notify_fn: 0x800004000 },
  },
  stage_view: stageView,
  malloc: (n) => {
    const p = bump;
    bump += Math.ceil(n / 8) * 8;
    return BACKING + p;
  },
  write32: (a, v) => stageView.setUint32(a - BACKING, v >>> 0, true),
  write64: (a, v) => {
    stageView.setUint32(a - BACKING, Number(BigInt(v) & 0xffffffffn), true);
    stageView.setUint32(a - BACKING + 4, Number((BigInt(v) >> 32n) & 0xffffffffn), true);
  },
  beacon: (tag, data) => sandbox.__beacons.push({ tag, data }),
  __beacons: [],
  flush_beacons: () => {},
  __lastErrno: 0,
  read_memory: (addr, len, label) => {
    const m = (sandbox.__msgs || {})[Number(addr)];
    if (m === undefined) throw new Error('MOCK_READ_UNMAPPED');
    return m + '\0\0\0\0\0\0\0\0';
  },
};

vm.createContext(sandbox);
try {
  vm.runInContext(src, sandbox, { filename: 'kernel_recon.js' });
  check(true, 'script loads');
} catch (e) {
  check(false, 'script loads -> ' + e.message);
  process.exit(1);
}

// ---- build the plan and simulate the pivot
try {
  const calls = sandbox.krecon_build_requests();
  check(Array.isArray(calls), 'build_requests returns array');
  check(calls.length <= 107, 'batch ' + calls.length + ' <= 107 (frozen ceiling)');
  const exposed = vm.runInContext('({ metas: KRECON_METAS })', sandbox);
  const metas = exposed.metas;
  // boot.js:374 prepends getpid and poc_notify before the recon plan
  check(metas.length === calls.length + 2, 'metas 1:1 with boot calls + plan (' + metas.length + ' = ' + calls.length + ' + 2)');
  let offBad = 0, argBad = 0;
  for (let i = 0; i < calls.length; i++) {
    for (const a of calls[i].args) if (typeof a === 'number' && !Number.isFinite(a)) argBad++;
    if (!Number.isSafeInteger(calls[i].address)) argBad++;
  }
  for (const m of metas) {
    if (m.buf !== undefined) {
      const off = m.buf - BACKING;
      if (off < 0 || off + (m.len || 8) > STAGE_SIZE) offBad++;
    }
    if (m.size !== undefined) {
      const off = m.size - BACKING;
      if (off < 0 || off + 8 > STAGE_SIZE) offBad++;
    }
  }
  check(argBad === 0, 'all call args finite/addresses safe');
  check(offBad === 0, 'all window offsets in stage bounds');

  // ---- simulate results: seed the slots, then run the report
  const seed = (i, v) => {
    const big = v < 0 ? (1n << 64n) + BigInt(v) : BigInt(v);
    stageView.setUint32(RESULT_OFF + i * 8, Number(big & 0xffffffffn), true);
    stageView.setUint32(RESULT_OFF + i * 8 + 4, Number((big >> 32n) & 0xffffffffn), true);
  };
  const STRPTR = 0x800005000;
  let firstStr = true;
  let probeFails = 0;
  const nameIdx = {};
  metas.forEach((m, i) => {
    if (m.name) nameIdx[m.name] = i;
    if (m.kind === 'str') {
      sandbox.__lastErrno = firstStr ? 0 : sandbox.__lastErrno;
      const ptr = STRPTR + i * 0x100;
      const msgs = { 0: 'Success', 1: 'Operation not permitted', 47: 'Operation not supported' };
      (sandbox.__msgs = sandbox.__msgs || {})[ptr] = msgs[sandbox.__lastErrno] || 'Unknown error';
      seed(i, ptr);
      firstStr = false;
      return;
    }
    if (m.name === 'pid') { seed(i, 345); return; }
    if (m.name === 'uid') { seed(i, 1); return; }
    if (m.name === 'sandbox') { seed(i, 1); return; }
    if (m.name === 'celladdr') { seed(i, 0x81242d258); return; }
    if (m.name === 'sock4') { seed(i, 3); sandbox.__lastErrno = 0; return; }
    if (m.name === 'sock6') { seed(i, 4); sandbox.__lastErrno = 0; return; }
    if (m.name === 'rnd') { seed(i, 5); sandbox.__lastErrno = 0; return; }
    if (m.name === 'root') { seed(i, 6); sandbox.__lastErrno = 0; return; }
    if (m.name === 'pipewin') {
      seed(i, 0);
      stageView.setUint32(m.buf - BACKING, 7, true); // the copyout clobbers the tag (success)
      stageView.setUint32(m.buf - BACKING + 4, 8, true);
      sandbox.__lastErrno = 0;
      return;
    }
    if (m.name === 'kqueue') { seed(i, 9); sandbox.__lastErrno = 0; return; }
    if (m.name === 'af666') { seed(i, -47); sandbox.__lastErrno = 47; return; }
    if (m.name === 'guard') { seed(i, 0); return; }
    if (m.kind === 'text') {
      seed(i, 0);
      const s = 'FreeBSD\0';
      for (let k = 0; k < s.length; k++) stageView.setUint8(m.buf - BACKING + k, s.charCodeAt(k));
      return;
    }
    // everything else = a failed probe (EPERM)
    seed(i, -1);
    probeFails++;
    sandbox.__lastErrno = 1;
  });
  sandbox.recon_report();
  const beacons = sandbox.__beacons;
  check(beacons.length === 2, 'exactly 2 beacons (REPORT + DONE), got ' + beacons.length);
  const rep = beacons[0];
  check(rep.tag === 'KRECON-REPORT', 'first beacon = KRECON-REPORT');
  let body = null;
  try { body = JSON.parse(rep.data); check(true, 'report body = valid JSON'); } catch (e) { check(false, 'report body = valid JSON -> ' + e.message); }
  if (body) {
    check(rep.data.length <= 6000, 'report body ' + rep.data.length + ' <= 6000');
    check(body.rev === 'v6c', 'rev = v6c');
    check(typeof body.regime === 'string' && ['rax', 'cell', 'dead', 'noaf', 'fd'].includes(body.regime), 'regime field = ' + body.regime);
    check(body.stale === false || body.stale === true || body.stale === null, 'stale field present');
    if (strict) check(body.caps && body.caps.socket === 1 && body.caps.file === 1 && body.caps.pipe === 1 && body.caps.kqueue === 1, 'capability flags computed');
    else check(body.caps && typeof body.caps.socket === 'number', 'caps object present (variant mode)');
    if (body.af666 !== null) check(body.af666 === -47, 'af666 verbatim = ' + body.af666);
    else check(true, 'af666 absent (variant mode)');
    check(Array.isArray(body.d) && body.d.length > 0, 'detail array present (' + body.d.length + ')');
    check(body.d.every((x) => typeof x.s === 'number'), 'every element has its slot id (B3)');
    const kernItem = body.d.find((x) => x.n === 'kern1' || x.n === 'g0');
    if (kernItem) {
      check(kernItem.e === 1 && kernItem.cls === 'sandbox-blocked', 'R4 classification applied in-run');
      check(kernItem.t === kernItem.s, 'G2 tag readable on a FAILED window (B4)');
    } else check(true, 'grid names absent (variant mode)');
    const strItems = body.d.filter((x) => x.m !== undefined);
    check(strItems.length >= 2, 'strerror captures decoded (' + strItems.length + ')');
        check(strItems[0] && strItems[0].m === 'Success', 'BEFORE capture = the zero message (R3)');
  }
  const done = beacons[1];
  check(done && done.tag === 'KRECON-DONE', 'DONE marker present');
} catch (e) {
  check(false, 'run threw: ' + (e && e.stack || e).toString().split('\n').slice(0, 3).join(' | '));
}

console.log(failures.length ? '\nDRY RUN FAILED: ' + failures.length + ' assert(s)' : '\nDRY RUN CLEAN');
process.exit(failures.length ? 1 : 0);
