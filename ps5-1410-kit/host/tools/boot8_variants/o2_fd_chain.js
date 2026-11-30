#!/usr/bin/env node
'use strict';
// O2 (brief 4 section 6): an fd without a socket -> Boot 8 = the fd chain:
// fstat on every fd the v6c report returned, the write/read self-echo on
// the pipe pair (the userland data-path proof), lseek on the random fd,
// then the ioctl sweep. sys numbers: fstat 189 = core.js 0xbd, read 3,
// write 4, lseek 478 = core.js 0x1de, ioctl 54 = core.js 0x36.
// FDs = PATCHED AT HARVEST from the v6c report.
const { finish, load, applyPatch, verify } = require('./_variantlib.js');
let src = load();
// HARVEST: set these from the v6c report
const FD_R = 7; // <- PATCH ME (the pipewin low dword)
const FD_W = 8; // <- PATCH ME (the pipewin high dword)
const FD_RND = 5; // <- PATCH ME (the rnd ret)
const kernOld = [
  '  const kern_nodes = [1, 2, 3, 4, 10, 20, 21, 22, 23, 24];',
  '  for (let i = 0; i < kern_nodes.length; i++) {',
  "    krecon_probe([1, kern_nodes[i]], 'kern' + kern_nodes[i]);",
  '    krecon_str();',
  '  }',
].join('\n');
const o2New = [
  '  // O2: fd chain (the real fds from the v6c report)',
  '  const sb = malloc(0x80);',
  "  krecon_req(SYSCALL.fstat, [FD_RND, sb], { kind: 'val', name: 'fstat_rnd' }); krecon_str();",
  "  krecon_req(SYSCALL.fstat, [FD_R, sb], { kind: 'val', name: 'fstat_r' }); krecon_str();",
  "  krecon_req(SYSCALL.fstat, [FD_W, sb], { kind: 'val', name: 'fstat_w' }); krecon_str();",
  '  const echo = malloc(0x20);',
  '  write32(echo, 0x5a475a49); // ZIGZ',
  "  krecon_req(SYSCALL.write, [FD_W, echo, 4], { kind: 'val', name: 'pipe_write' }); krecon_str();",
  '  const back = malloc(0x20);',
  "  krecon_req(SYSCALL.read, [FD_R, back, 4], { kind: 'hex', name: 'pipe_read', buf: back, len: 4 }); krecon_str();",
  "  krecon_req(SYSCALL.lseek, [FD_RND, 0, 1], { kind: 'val', name: 'lseek_cur' }); krecon_str();",
  '  const iobuf = malloc(0x20);',
  "  krecon_req(SYSCALL.ioctl, [FD_RND, 1, iobuf], { kind: 'val', name: 'ioctl_1' }); krecon_str();",
  "  krecon_req(SYSCALL.ioctl, [FD_RND, 3, iobuf], { kind: 'val', name: 'ioctl_3' }); krecon_str();",
].join('\n');
src = applyPatch(src, kernOld, o2New, 'kern block -> O2');
finish(src.split('\n'));
verify();
