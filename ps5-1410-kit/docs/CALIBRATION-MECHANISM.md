# CALIBRATION-MECHANISM.md — the drift law, from the source

Written before any L0 edit (Gate Zero, mission brief 2 §2). All claims cite file:line.
Baseline tree = commit 0d18461b (the guaranteed-landing v3 set).

Files referenced (relative to `host/www/galberik/document/en/ps5/src/`):
`webkit/arw.js`, `firmware/calibration/14.10.js`, `native/boot.js`, `native/arena.js`,
`core.js`, `poc/kernel_recon.js`, `poc/payload.js`.

---

## M1 — what is `got`, where computed, what it counts

`got` = the *measured spray index* of the heap cell that received the calibration write.
Two branches, both in `run_calibration()` (webkit/arw.js, `//#region Calibration`):

- **string branch**: `idx = sh[0].idx` where `sh = string_delta(pre_strings.snap,
  post_strings).hits` — the index into `spray_strings[]` whose 60-char in-string data
  contains the hash-table cell that `font_sets[0].add(target)` mutated (`CAL_ADD` at
  `T0 = slot0 + 0x30`, `run_calibration`). Verdict:
  `INCONCLUSIVE_CAL_INDEX_DRIFT|got=<idx>|want=early_string_index`.
- **dash branch**: `idx = direct.hits[0]` — the carrier-canvas context whose line-dash
  array received the write (the `second_hit` in `scan_contexts('CAL_POST','second')`).
  Verdict: `INCONCLUSIVE_DIRECT_DASH_INDEX_DRIFT|got=<idx>|want=early_dash_index`.

So `got` counts the **spray order** of `make_string(t)` calls (t=0 sprayed first).
Direction of allocation was confirmed from `make_phase_plan` (arw.js `//#region
Geometry`): `ordinal = 2 + 2*(STREAM_PAIR_COUNT - idx) + STAGE_BIAS_CELLS`,
`alloc_base = page0 - page_steps*PAGE_SIZE + next_slot*80` — larger idx ⇒ larger
ordinal ⇒ **lower address**. The strings therefore fill the slot stream in
increasing-address order, ending just below `page0` (derived from the measured
`victim_table`). One sprayed string consumes **2 slots** (per-iteration: the string
object and the canvas `save()`/lineWidth state in the then-getter loop).

## M2 — what is `want`, where derived, why it changes

`want` is a **per-boot prediction**, not a constant (webkit/arw.js, the `then` getter
in `init_fontface`):

```js
early_string_index = EARLY_STRING_INDEX - winner_delta + table_shift;
early_dash_index   = EARLY_DASH_INDEX   - winner_delta + table_shift;
```

- `EARLY_STRING_INDEX` / `EARLY_DASH_INDEX` = static constants from
  `GEOMETRY` (firmware/calibration/14.10.js:5-6 — both **1509**).
- `winner_delta = early_winner - WINNER_ANCHOR` — measured per boot
  (`WINNER_ANCHOR = GEOMETRY.winner_anchor = 41`).
- `table_shift = clamp(±6, floor((0x3850 - (early_real_table & 0x3fff)) / 0x140) * 2)`
  — measured from the victim table's page alignment, per boot.

**The "inversion" in the recorded numbers is explained: nothing inverted.**
`want` changed between iterations because its measured terms vary per boot:

| config (iteration) | want | got | delta | boot hygiene |
|---|---|---|---|---|
| v3 exact (baseline, landed ×8) | =got | =got | 0 | clean single attempts |
| iter 3: `/zeta/plan.json` fetch added pre-spray | 1510 | 1509 | −1 | single attempt |
| iter 4: `kernel_dump.js` extra pre-spray load | 1511 | 1510 | −1 | single attempt |
| iter 5: v3 files + payload-inline probes | 1511 | 1510 | −1 | **CONFOUNDED — retry storm (7 verdicts / 3 boots, ~2.5 s crash-loop cadence)** |

The invariant is `want − got = 1` whenever one extra allocation sits in the pre-spray
slot stream; the absolute values move with the boot. Iteration 5's datum is **not
clean** (spent-boot heap residue shifts later attempts); it is retained in the table
but marked confounded, and Boot 1 of this mission replaces it with a clean
single-attempt measurement.

## M3 — knob direction

To make `want == got`, **decrease `GEOMETRY.early_string_index` and
`GEOMETRY.early_dash_index` by (want − got)** (one digit each in a data file —
firmware/calibration/14.10.js:5-6). Evidence chain:

1. The gate `if (idx !== early_string_index) { verdict DRIFT; return; }` compares
   prediction (`want`, from the constant) against measurement (`got`).
2. The early plans are built at `early_string_index` inside the then-getter and must
   survive `same_phase_plan(plan, derived)` where `derived = make_phase_plan(branch,
   page0, idx)` uses the **measured** idx — shifting the constant moves the early plan
   onto the measured idx.
3. Stage placement is re-derived from the measured idx and independently re-validated
   by the 72 marker checks in `run_preplaced_graph` (`STAGE_ADDRESS_VALIDATION` catch
   on failure) — a residual geometry error cannot pass silently.

Pre-registered fallback (Strategy B, revised): the brief's B1 `CAL_PAD` pad-loop in
arw.js is **rejected** — it adds runtime allocations inside the pre-spray window,
which is exactly the drift mechanism. The geometry constant is the same effect with
zero allocation change and no code path.

## M4 — which spray constant is safely changeable: none; candidates rejected

| constant | consumers | verdict |
|---|---|---|
| `FACE_CARRIER_COUNT` (2000) | face spray loop + `find_winner` scan bound + `WINNER_ANCHOR=41` index relation | REJECT — shifts every face index and the winner anchor |
| `STREAM_PAIR_COUNT` (1700) | spray loop bound + `make_phase_plan` ordinal + `baseline === STREAM_PAIR_COUNT` checks + `idx+5 < STREAM_PAIR_COUNT` bounds | REJECT — breaks ordinal geometry |
| `STRING_CHAR_COUNT` (60) | string size class + in-string hash-table layout (`HASH_TABLE_OFFSET=28`) | REJECT — changes the object size class |
| `BEACON_CAPACITY` (128) | top-level beacon ring arrays | REJECT — allocation delta + truncation risk |

Conclusion: every runtime spray constant is consumed downstream. The only
length-preserving knob = the `GEOMETRY` calibration constants (M3).

## M5 — what boot.js:206 asserts and what trips it

`resolve_kernel(module)` (native/boot.js:184-236):

```js
const strerror_ptr = read_lib_pointer(impl.wk_strerror_got, 'STRERROR_GOT');
if (!in_lib(strerror_ptr) || in_module(strerror_ptr)) throw new Error('STRERROR_GOT');
```

`read_lib_pointer` reads the client module's GOT slot for `strerror` at
`module + impl.wk_strerror_got` (3 attempts). The assertion = the module's GOT still
points into the shared-library range (`in_lib` = 0x800000000..0x900000000) and not
back into the client module. `module` is derived in `read_client_module()` as
`client_address_point - impl.wk_client_ap`, where `client_address_point` is located
through the stage consumer table — i.e. the check asserts the **native-phase object
locations are correct**. A displacement between the face spray and the stage/module
location makes the GOT read return garbage ⇒ `STAGE_STOP|STRERROR_GOT`
(boot.js:442 verdict wrapper).

It is a **native-phase** gate: it fires on mid-flow/pivot-time displacement (the L3
family — the crash-loop boots), not on the pre-spray string-index drift (which stops
earlier in `run_calibration`, before any native-phase machinery).

---

## The allocation-exactness model (working hypothesis, falsifiable)

- The chain's geometry assumes an exact pre-spray slot stream; **one extra pre-spray
  allocation event ⇒ `want − got = 1`** (two clean confirmations: the fetch, the
  extra script load).
- **Unresolved Q1**: is the sensitivity per allocation *event* or per *source byte*?
  Iteration 3 (+1 fetch) and iteration 4 (+1 script file) both = −1 regardless of
  source size; iteration 5 (+~1.5 KB payload source) also = −1 but is confounded.
  **Boot 1 (L0, byte-length-matched source, zero new allocations) discriminates**:
  if it lands clean, event-neutrality holds and the byte-length law is sufficient.
- **Unresolved Q2**: if Boot 1 still drifts (got = want − 1), does the geometry −1
  shift produce a full landing? (Boot 2 = L0 + constant −1; prediction pre-registered
  in docs/CONSOLE-RUN-CARD.txt.)
- **Unresolved Q3**: whether confirmation #3's drift was boot-hygiene residue rather
  than a payload-source effect (Boot 1 answers implicitly; a clean Boot 1 = yes).

---

## BOOT 1 RESULT (22:30:28, verdict 293) — Strategy A CONFIRMED

- **Q1 answered**: byte-length-matched, shape-preserving slot swap = zero drift.
  `PACKED_SELF_READ idx=1509` = got==want; full landing with the L0 payload on
  the FIRST boot. The instrument works; all future rungs ride it.
- The guard installed: `sigaction(SIGSYS=12, SIG_IGN)` = 0x0.
- Both kldstat forms = -1 (displayed EPERM; true errno cell unwired — the
  report's "errno" = |ret|). Track-A kld route closed from the browser lane.
- Anomaly: the fw translate/read = EPERM this boot (session 1: worked x4);
  version/osrelease reads unaffected. Watch.
- Confirmed-bank: the absent-slot "errno" discriminator = a one-slot
  refinement calling `targets.errno_fn` after a -1 probe (L1+ candidate).

## The kld rung correction (evidence already in the repo — do not re-litigate)

The brief's L0 assumes `kldstat` is callable. The vendored SYSCALL table has **no kld
entries at all** (core.js:93-147 — no `kld*` keys); the summary's `kldstat=0x94/
kldnext=0x92` memory is unverified and was never in the table. Sourced numbers:

- PS5 syscall table: `0x133 sys_kldnext`, `0x134 sys_kldstat`
  (psdevwiki.com/ps5/Syscalls).
- **On 14.10 these slots are ABSENT**: the kernel terminates the caller under the
  default SIGSYS disposition; with SIG_IGN installed they return −1 — not a hostile
  handler, a missing table entry. Evidence:
  `docs/SYSCALL_ABSENT_VS_LETHAL.md` ("307 kldnext, 308 kldstat, 337 kldsym ...
  terminate the process inside the call"; "with SIG_IGN installed every one returns
  −1"), README.md:181 and README.md:227-229 (probes 56k4/56k5/171a), and
  `docs/PRIVATE_KLDSYM_337_STATIC_AUDIT_2026-10-21.md`.

Consequences for the rung ladder (deviation from the brief, justified by the
no-invent rule and the above citations):

- **kldnext is dropped as a separate rung**: it is the same absent trampoline as
  kldstat; zero marginal information.
- **L0 = fault guard + two kldstat forms**: `sigaction(SIGSYS, SIG_IGN)` first (the
  §7 per-call fault guard — absent-slot calls become −1 returns instead of killing
  the pivot), then `kldstat(1, &stat)` and `kldstat(0, &stat{name:"kernel"})`. This
  closes the kld question **from the browser lane on this exact boot** (the build
  string gate runs in the same batch), with the errno of an absent slot recorded
  (unrecorded until now: what errno the −1 carries).
- **L1 = cpuset_getaffinity + rtprio_thread** (both numbers live-verified members of
  the chain table: cpuset_getaffinity 0x1e7, rtprio_thread 0x1d2, core.js:138,142).
  Two cpuset shapes ride two slots because the numeric `CPU_LEVEL_*`/`CPU_WHICH_*`
  values could not be confirmed offline (man pages give names, not numbers —
  man.freebsd.org cpuset(2)): shape A `(1,2,−1)`, shape B `(3,3,−1)` — under either
  plausible FreeBSD numbering at least one is valid, so one boot resolves the
  constants via the errnos. Prediction pre-registered in the run card.
- **L2 = the A3a/A3b mib taxonomy** (`{6,k}` k=0..30, `{4,k}` k=0..40 = 72 nodes;
  sysctl = 0xca, live-verified) — swaps the 88 probe slots for 8 kept permitted kern
  nodes + 72 taxonomy nodes + 8 kept proc nodes = 88 exactly.
- If L0's kldstat returns −1/absent (expected), `struct kld_file_stat.address` is
  **unobtainable on retail 14.10 by construction** and the kernel-VA hunt moves to
  L1/L2 + the dump ask (unchanged critical path).
