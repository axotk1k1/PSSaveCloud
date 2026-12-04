#ifndef PSCLOUD_SHARING_H
#define PSCLOUD_SHARING_H
#include <stddef.h>
#define PSCLOUD_SHARE_LIMIT (512U*1024U*1024U)
/* Optional behavior; NULL means the strict defaults (all slots, exact version,
 * every package slot must exist on the receiver). */
struct pscloud_share_options {
    const char *only;   /* export: comma-separated slot names, NULL/empty = all */
    int allow_version;  /* check/restore: accept a package from an older or unknown game version */
    int skip_missing;   /* check/restore: skip package slots the receiver profile does not have */
    int create_missing; /* restore: create package slots the profile lacks (check: they are skipped) */
    int not_installed;  /* check/restore: the game is not installed here; write without a version check */
    const char *into;   /* check/restore: "SOURCE=TARGET,..." puts a package slot into an existing slot with another name */
    const char *from_title; /* check/restore: the package is another title's save (another region of
                             * the same game). Only the "into" pairs are written, into slots that
                             * exist here, after the keystone and file names are found to match. */
    int live;           /* export only: the game may be running; a copy of each save file is read */
    const char *system_root; /* "" on the PS5; tests point it at a folder (save list database) */
    int other_profile; /* check/restore: the package is another profile's save, written into this
                        * one. With from_title equal to the title, the keystone must match but the
                        * files may differ, as in an ordinary import. */
    void (*progress)(int step,unsigned slot,unsigned slots); /* check/restore, may be NULL */
    int keystone_warn; /* check/restore from another title: a different game key is reported as a
                        * warning instead of a refusal. The receiving save keeps its own keystone
                        * either way; the game may still refuse data of another build. */
};
/* What a check or restore is doing: keeping a copy of a save here, writing into a temporary
 * copy of it (which stays bound to this profile), replacing the live saves. */
enum pscloud_share_step {PSCLOUD_STEP_SAFETY=1,PSCLOUD_STEP_WRITE,PSCLOUD_STEP_REPLACE};
/* Generic decrypted, multi-slot format; distinct from same-console backups.
 * mode: 0 export, 1 staged check, 2 explicitly confirmed live restore.
 * Export of a game that is not installed records GAME_VERSION=unknown.
 * Caller must establish game closure and require confirmation for mode 2. */
int pscloud_share_game(const char *home,const char *root,const char *appmeta,
                      const char *user,const char *title,int mode,
                      const unsigned char *archive,size_t size,
                      const struct pscloud_share_options *options,
                      char published[128],char checksum[65]);
int pscloud_share_validate(const unsigned char *archive,size_t size,const char *title);
/* Reason for the last refusal (empty when none was recorded). */
const char *pscloud_share_error(void);
/* Warnings of the last check or restore (empty when none), such as a different game key. */
const char *pscloud_share_warning(void);
int pscloud_firmware_valid(unsigned fw);
#endif
