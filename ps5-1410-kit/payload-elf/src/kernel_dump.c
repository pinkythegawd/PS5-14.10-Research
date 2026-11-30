/* Kernel dumper (SKELETON).
 *
 * Runs inside the payload ELF after the kernel R/W primitive is live:
 *   1. resolve kernel base via the fault-code oracle route
 *      (docs/FAULT_CODE_ORACLE_14_10.md) or the leak established by stage 2;
 *   2. dump kernel text + data in 4 KiB chunks;
 *   3. stream chunks to the host (HTTP POST /beacon/KDUMP/<index>) or write
 *      them to /data/PS5_1410_kernel.bin for USB extraction.
 *
 * The repo already has the analysis tooling for the resulting image:
 * tools/v1360-dumper/ and docs/KERNEL_DUMP_ANALYSIS.md.
 */
#include "payload.h"

int kernel_dump(void) {
    /* chunk loop lands here; each chunk is POSTed as:
     *   POST /beacon/KDUMP-<chunk_index>  body = raw bytes (<= 32 KiB)   */
    return -1; /* not implemented until the R/W primitive is wired */
}
