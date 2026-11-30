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

  // zetaHEN fork: kernel dump (mission Track B) fires here when armed —
  // this is the healthy native-call window. kdump_pre_run stays in standby
  // until both the confirmed base and a read primitive exist.
  if (typeof kdump_pre_run === 'function') kdump_pre_run();

  return plan;
}
