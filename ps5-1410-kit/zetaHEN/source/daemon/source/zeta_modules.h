/* zetaHEN feature modules - shared registry (all gamer/community features).
 * Each module exposes zeta_<name>_init(fw) returning 0 on success.
 * The dispatcher (zetahen_features.c) is called once from daemon main(). */
#ifndef ZETA_MODULES_H
#define ZETA_MODULES_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

int zeta_trainer_init(unsigned fw);        /* cheat engine + per-title DB */
int zeta_profiles_init(unsigned fw);       /* game profiles: one-tap launch */
int zeta_macros_init(unsigned fw);         /* controller remap + turbo */
int zeta_savemgr_init(unsigned fw);        /* save backup/restore to USB */
int zeta_quickresume_init(unsigned fw);    /* relaunch last game on wake */
int zeta_latency_init(unsigned fw);        /* VRR/CEC/input latency mode */
int zeta_hud_init(unsigned fw);            /* battery/temp/ping overlay widgets */
int zeta_updates_init(unsigned fw);        /* self + plugin + cheat DB updates */
int zeta_crashreport_init(unsigned fw);    /* crash reports -> host page */
int zeta_filemgr_init(unsigned fw);        /* web file manager daemon API */
int zeta_chiaki_init(unsigned fw);         /* Remote Play one-click */
int zeta_updateblock_init(unsigned fw);    /* PSN-block status widget */
int zeta_i18n_init(unsigned fw);           /* Toolbox multi-language */
int zeta_settings_sync_init(unsigned fw);  /* config export/import */

/* called from daemon main() after fw detection */
int zetahen_features_init(unsigned fw);

#ifdef __cplusplus
}  /* extern "C" */
#endif

#endif
