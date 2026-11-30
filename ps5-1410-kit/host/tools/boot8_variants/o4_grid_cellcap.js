#!/usr/bin/env node
'use strict';
// O4 (brief 4 section 6): regime = rax-masked with the cell live -> the
// grid = re-probed WITH the per-slot strerror capture so every node gains
// its true errno. Subset = 36 probes x 2 slots + the base = fits the
// frozen ceiling: the kern alive-map (10), hw 0-12 (13), net 0-12 (13).
const { finish, load, applyPatch, verify } = require('./_variantlib.js');
let src = load();
const kernOld = [
  '  const kern_nodes = [1, 2, 3, 4, 10, 20, 21, 22, 23, 24];',
  '  for (let i = 0; i < kern_nodes.length; i++) {',
  "    krecon_probe([1, kern_nodes[i]], 'kern' + kern_nodes[i]);",
  '    krecon_str();',
  '  }',
].join('\n');
const o4New = [
  '  // O4: the grid with per-slot cell capture (36 probes x 2)',
  '  const grid = [];',
  '  const kernSet = [1, 2, 3, 4, 10, 20, 21, 22, 23, 24];',
  '  for (let k = 0; k < kernSet.length; k++) grid.push([1, kernSet[k]]);',
  '  for (let h = 0; h <= 12; h++) grid.push([6, h]);',
  '  for (let n = 0; n <= 12; n++) grid.push([4, n]);',
  '  for (let i = 0; i < grid.length; i++) {',
  "    krecon_probe(grid[i], 'g' + i);",
  '    krecon_str();',
  '  }',
].join('\n');
src = applyPatch(src, "  const fw_name = krecon_string_arg('kern.sdk_version');\n  const fw_mib = malloc(8);\n  const fw_xlen = malloc(8);\n  write64(fw_xlen, 0x70);\n  krecon_req(SYSCALL.sysctl, [0x300000000, 2, fw_mib, fw_xlen, fw_name.buf, fw_name.len], { kind: 'val', name: '' });\n", "", 'drop 0');
src = applyPatch(src, kernOld, o4New, 'kern block -> O4');
finish(src.split('\n'));
verify();
