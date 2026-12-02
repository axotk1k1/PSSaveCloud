#ifndef PSCLOUD_SLOTCREATE_H
#define PSCLOUD_SLOTCREATE_H
#include <stddef.h>
#include <stdint.h>
/* Whose save it is, as param.sfo records it: the account (8 bytes, little-endian) and the
 * local profile number (USER_ID, or PARAMS+4 on PS5). account NULL keeps the account. Both
 * fields are located before anything is written. Returns what changed (1 account, 2 profile
 * number), or -1 when a field to be written is absent. */
int pscloud_sfo_rebind(unsigned char *sfo,size_t size,const unsigned char *account,uint32_t user);
/* The account of a console profile from the console's user registry, found by the profile's
 * name. 1 an account is recorded, 0 the profile has none (offline, never activated),
 * -1 unknown (registry unavailable, or no single profile of that name). */
int pscloud_registry_account(const char *home,const char *user,unsigned char account[8]);
/* The same, falling back on the account most saves of the profile carry in its save list.
 * *source is "registry", "saves" or "". 1 known, 0 not. */
int pscloud_profile_account(const char *home,const char *system_root,const char *user,unsigned char account[8],const char **source);
/* Creates save slot <slot> for <title> in profile <user> on this console, the way the
 * console makes saves: a new save container (console create call), sce_sys copied from
 * another slot of the same game in the same profile (its keystone and identity) with
 * this slot's name, size, revision and time, the slot icon, and one row in the save
 * database. The new slot holds no game files yet; the caller fills it with a normal
 * import. Needs a slot of the game in that profile, or the source's sce_sys (see below).
 * system_root is "" on the PS5. Returns 0 on success; *why is set on failure. */
/* The source slot's sce_sys from a package (V2); fields may be NULL. With it, a game the
 * profile never had can get a slot: keystone and texts from the source, the account and
 * profile number from another save in this profile. */
/* template_slot: prefer this slot of the game as the identity of the new one. own_titles: the
 * new slot takes the source's main title too, not the template's (a save moved from another
 * region of the game). may_clone: when the console makes a smaller container than requested
 * (12.40, 13.60), the new slot is a copy of a save of the same game here instead, with that
 * save's size; its old game files are cleared by the import that fills it. All may be zero. */
struct pscloud_source_sys {const unsigned char *sfo,*keystone;size_t sfo_size,keystone_size;const char *template_slot;int own_titles,may_clone;};
int pscloud_create_slot(const char *home,const char *system_root,const char *root,const char *user,const char *title,const char *slot,size_t capacity,const struct pscloud_source_sys *from,const char **why);
/* Removes a slot that pscloud_create_slot made (container, icon and database row). */
int pscloud_remove_created_slot(const char *home,const char *system_root,const char *user,const char *title,const char *slot);
#endif
