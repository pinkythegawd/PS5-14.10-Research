function poc_syscall(id, args = []) {
  return { rax: id, address: native_context.targets.syscall_wrapper, args: args };
}

function poc_call(address, args = []) {
  return { address: address, args: args };
}

function poc_notify(request) {
  return poc_call(native_context.targets.notify_fn, [0, request, 0xc30, 0]);
}

function poc_run() {
  const request = malloc(0xc30);

  write32(request + 0x10, 0xffffffff);
  write32(request + 0x2c, 1);
  write_string(request + 0x2d, 'Galberik Userland. @Andriushkajs');
  write_string(request + 0x42d, 'cxml://psnotification/tex_icon_system');

  const plan = [poc_notify(request)];

  // zetaHEN fork: append the kernel-recon batch (read-only syscalls) if the
  // recon module is loaded. Its results are read back post-verdict by
  // recon_report() and beaconed as KRECON-*.
  if (typeof krecon_build_requests === 'function') {
    const recon = krecon_build_requests();
    for (const call of recon) plan.push(call);
  }

  // zetaHEN fork: leak probes (Track A Tier 1) appended inline — payload.js
  // is the only calibration-safe injection point (mid-flow evals of extra
  // scripts kill the pass-2 pivot; live finding). Uses the recon module's
  // helpers + v3-compatible metas (val/hex) so recon_report reads them.
  if (typeof krecon_req === 'function') {
    // A1a: kldstat(-1, &stat{name:"kernel"}) — stat.address @+0x410 (amd64)
    const kstat = malloc(0x420);
    const kstat_off = kstat - native_context.stage.backing;
    stage_view.setUint32(kstat_off, 1, true); // version = 1
    const kname = new TextEncoder().encode('kernel');
    for (let i = 0; i < kname.length; i++) stage_view.setUint8(kstat_off + 8 + i, kname[i]);
    // window at +0x400 so the v3 hex report (64B cap) shows the +0x410 address
    krecon_req(0x94, [-1, kstat], { kind: 'hex', name: 'kldstat@400', buf: kstat + 0x400, len: 0x20 });

    // A1b: kldnext(0) -> first module id
    krecon_req(0x92, [0], { kind: 'val', name: 'kldnext0' });

    // A6: cpuset_getaffinity(3,1,-1,0x100,&mask)
    const mask = malloc(0x100);
    krecon_req(SYSCALL.cpuset_getaffinity, [3, 1, -1, 0x100, mask], { kind: 'hex', name: 'cpuset', buf: mask, len: 0x40 });

    // A14: rtprio_thread(RTP_LOOKUP=0, 0, &rtprio)
    const rtp = malloc(0x10);
    krecon_req(SYSCALL.rtprio_thread, [0, 0, rtp], { kind: 'hex', name: 'rtprio', buf: rtp, len: 0x10 });

    for (const call of KRECON_REQUESTS.splice(KRECON_REQUESTS.length - 4)) plan.push(call);
  }

  return plan;
}
