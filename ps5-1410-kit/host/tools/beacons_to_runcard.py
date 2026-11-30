#!/usr/bin/env python
"""H2 (brief 4): parse the single-beacon KRECON-REPORT JSON and append a
machine-written verdict block to docs/CONSOLE-RUN-CARD.txt. Applies the
brief's live rules: the cell staleness rule (R3: a non-zero before-value =
INCONCLUSIVE_REGIME_STALE), the R4 classification per probe, and the
O-branch selection for Boot 8. One line per failed probe. No padding.

Usage: python host/tools/beacons_to_runcard.py [captures.log] [--label TEXT]
Falls back to the newest beacons_*.log in host/autoloader/captures/.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAPTURES = os.path.join(ROOT, "host", "autoloader", "captures")
RUN_CARD = os.path.join(ROOT, "docs", "CONSOLE-RUN-CARD.txt")

ENAME_CLS = {
    1: "sandbox-blocked",
    78: "absent",
    22: "alive-and-reachable",
    14: "pointer-form",
}


def newest_log():
    logs = [f for f in os.listdir(CAPTURES) if f.startswith("beacons_") and f.endswith(".log")]
    return os.path.join(CAPTURES, max(logs)) if logs else None


def find_last_report(path):
    last = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("tag") == "KRECON-REPORT":
                try:
                    last = json.loads(d["body"])
                except Exception:
                    last = None
    return last


def serve_shas(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("tag") == "SERVE-SHA":
                out.append(d["body"])
    return out


def main():
    log_path = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else newest_log()
    if not log_path or not os.path.isfile(log_path):
        print("no capture log found")
        return 1
    label = ""
    if "--label" in sys.argv:
        label = sys.argv[sys.argv.index("--label") + 1]
    body = find_last_report(log_path)
    if not body:
        print("no KRECON-REPORT JSON in " + log_path)
        return 1

    lines = []
    lines.append("MACHINE VERDICT BLOCK (beacons_to_runcard.py, " + os.path.basename(log_path) + ")")
    lines.append("  file=" + (body.get("sha") or "?")[:16] + " batch=" + str(body.get("batch")))
    stale = body.get("stale")
    regime = body.get("regime")
    if stale is True:
        verdict_class = "INCONCLUSIVE_REGIME_STALE (the before-cell was non-zero)"
    elif regime == "rax":
        verdict_class = "REGIME SETTLED: rax = -errno; every |ret| in the grid = a true errno (G3 binds now)"
    elif regime == "cell":
        verdict_class = "REGIME SETTLED: rax = -1 masked; the thread cell = the errno copy (the per-slot strdecode = the true errnos)"
    elif regime == "dead":
        verdict_class = "INCONCLUSIVE: af666 = -1 and the cell did not change (the cell looks unwired; grids stay |ret|-only)"
    else:
        verdict_class = "INCONCLUSIVE: no af666 verdict"
    lines.append("  VERDICT CLASS: " + verdict_class)
    lines.append("  REGIME=" + str(regime) + " STALE=" + str(stale) + " AF666=" + str(body.get("af666")))
    cell = body.get("cell") or {}
    lines.append("  CELL before=" + repr(cell.get("before")) + " after=" + repr(cell.get("after")))
    caps = body.get("caps") or {}
    lines.append("  CAPS socket=" + str(caps.get("socket")) + " file=" + str(caps.get("file")) + " pipe=" + str(caps.get("pipe")) + " kqueue=" + str(caps.get("kqueue")) + " fstat=" + str(caps.get("fstat")) + " echo=" + str(caps.get("echo")))

    # one line per failed probe
    lines.append("  FAILED PROBES:")
    failed = 0
    for item in body.get("d") or []:
        r = item.get("r")
        if isinstance(r, int) and r < 0:
            failed += 1
            cls = item.get("cls") or ENAME_CLS.get(item.get("e"), "unclassified")
            lines.append("    " + str(item.get("n") or ("slot" + str(item.get("s")))) + " errno=" + str(item.get("e")) + "(" + str(item.get("en")) + ") cls=" + cls)
    if failed == 0:
        lines.append("    (none)")

    # O-branch selection
    if caps.get("socket"):
        branch = "O1 - Boot 8 = the P1 write-class ladder (socket present)"
    elif caps.get("file") or caps.get("pipe"):
        branch = "O2 - Boot 8 = the fd chain + the ioctl sweep (an fd without a socket)"
    elif regime == "rax" or regime == "cell":
        branch = "O3 - Boot 8 = the sharpest single shot; WHY-BROWSER-IS-CLOSED.md to be written (all EPERM, the regime settled)"
    else:
        branch = "UNSELECTED - the run must settle the regime first"
    lines.append("  BRANCH SELECTED: " + branch)
    if label:
        lines.append("  LABEL: " + label)
    for s in serve_shas(log_path)[-4:]:
        lines.append("  " + s)

    block = "\n".join(lines) + "\n"
    with open(RUN_CARD, "a", encoding="utf-8") as fh:
        fh.write("\n" + block)
    print(block)
    return 0


if __name__ == "__main__":
    sys.exit(main())
