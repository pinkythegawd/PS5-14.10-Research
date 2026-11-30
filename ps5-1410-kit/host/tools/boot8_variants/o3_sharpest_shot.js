#!/usr/bin/env node
'use strict';
// O3 (brief 4 section 6): all EPERM with the regime settled -> the sharpest
// remaining single shot = the LEAK-SWEEP-MATRIX A15 prerequisite: the dlsym
// slots (sys 591 = core.js 0x24f, present) thread the module-manager
// handle 0x2001 (static) to resolve internal fn pointers; the rets = the
// first non-null pointer-leak candidates outside the sysctl tree.
const { finish, load, applyPatch, verify } = require('./_variantlib.js');
let src = load();
const kernOld = [
  '  const kern_nodes = [1, 2, 3, 4, 10, 20, 21, 22, 23, 24];',
  '  for (let i = 0; i < kern_nodes.length; i++) {',
  "    krecon_probe([1, kern_nodes[i]], 'kern' + kern_nodes[i]);",
  '    krecon_str();',
  '  }',
].join('\n');
const o3New = [
  '  // O3: dlsym threading (the A15 prerequisite; the handle 0x2001 = static)',
  "  krecon_req(SYSCALL.dlsym, [0x2001, krecon_string_arg('sceKernelGetModuleListInternal').buf], { kind: 'val', name: 'dlsym_modlist' }); krecon_str();",
  "  krecon_req(SYSCALL.dlsym, [0x2001, krecon_string_arg('sceKernelModuleManager').buf], { kind: 'val', name: 'dlsym_modmgr' }); krecon_str();",
  "  krecon_req(SYSCALL.dlsym, [0x2001, krecon_string_arg('sceKernelGetProcessInfo').buf], { kind: 'val', name: 'dlsym_procinfo' }); krecon_str();",
].join('\n');
src = applyPatch(src, "  krecon_req(SYSCALL.socket, [2, 2, 0], { kind: 'val', name: 'sock4' }); krecon_str();\n", "", 'drop 0');
src = applyPatch(src, "  krecon_req(SYSCALL.socket, [28, 2, 0], { kind: 'val', name: 'sock6' }); krecon_str();\n", "", 'drop 1');
src = applyPatch(src, "  krecon_req(0x16a, [], { kind: 'val', name: 'kqueue' }); krecon_str();\n", "", 'drop 2');
src = applyPatch(src, "  krecon_req(SYSCALL.socket, [666, 2, 0], { kind: 'val', name: 'af666' }); krecon_str();\n", "", 'drop 3');
src = applyPatch(src, kernOld, o3New, 'kern block -> O3');
finish(src.split('\n'));
verify();
