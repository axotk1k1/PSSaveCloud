#ifndef PSCLOUD_SLOTCREATE_H
#define PSCLOUD_SLOTCREATE_H
#include <stddef.h>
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
