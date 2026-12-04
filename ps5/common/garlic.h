#ifndef PSCLOUD_GARLIC_H
#define PSCLOUD_GARLIC_H
/* Save archives made by GarlicMgr (earthonion/garlic-savemgr), read on this PS5.
 *
 * "Export All Decrypted" (<TITLE>_saves_dec.zip): <TITLE>/sdimg_<SLOT>/<files>, each slot with
 * sce_sys/param.sfo, sce_sys/keystone, sce_sys/icon0.png, the game's own files and a host-side
 * chives.json. "Export All Saves" (<TITLE>_saves.zip): <TITLE>/sdimg_<SLOT>, the console's
 * encrypted save containers; their key is sealed to the PS5 that made them.
 *
 * GarlicMgr puts the saves of every profile of the console into one archive under the same
 * names, so a name can occur more than once. Copies are told apart by the order of the archive
 * (a profile's saves come together) and, in a decrypted archive, by the account in param.sfo.
 * Saves whose name starts with sce_bu_ are the console's own backup copies of a slot.
 *
 * pscloud_garlic_package turns the saves of one profile into a PSSaveCloud portable package
 * (FORMAT=PSCLOUD_PORTABLE_GAME_V2, titled with the archive's game), which the sharing engine
 * writes into a profile and game of this console. Nothing here writes into a live save. */
#include <stddef.h>
#include <stdint.h>
#define PSCLOUD_GARLIC_SLOTS 512
#define PSCLOUD_GARLIC_FILES 20000
enum {PSCLOUD_GARLIC_UNKNOWN=0,PSCLOUD_GARLIC_DECRYPTED=1,PSCLOUD_GARLIC_ENCRYPTED=2};
struct pscloud_garlic_slot {
    char name[64];        /* the save's directory name: sdimg_ removed, sce_bu_ kept */
    unsigned group;       /* which profile's saves (0, 1, ...), in archive order */
    int backup;           /* a console backup copy (sce_bu_) */
    unsigned files;       /* game files (decrypted) or 1 (encrypted container) */
    unsigned long long bytes,capacity;
    int has_sfo;          /* param.sfo was read: the fields below are known */
    char account[17];     /* ACCOUNT_ID as a number in hex, "" when unknown */
    uint32_t user;        /* USER_ID, or PARAMS+4 */
    char title[10],directory[64],main_title[129],sub_title[129];
    int has_keystone;unsigned char keystone_hash[32];
};
struct pscloud_garlic_entry;
struct pscloud_garlic {
    int kind;
    char title[10];       /* the game the archive is for */
    unsigned slot_count,group_count,entry_count;
    struct pscloud_garlic_slot slots[PSCLOUD_GARLIC_SLOTS];
    struct pscloud_garlic_entry *entries;
};
/* Reads the archive's directory and every slot's metadata. 0 when it is a GarlicMgr archive. */
int pscloud_garlic_scan(int fd,struct pscloud_garlic *g);
void pscloud_garlic_free(struct pscloud_garlic *g);
/* Summary for the dashboard: {"kind":..,"title":..,"groups":[{"group":0,"account_id":..,"slots":[..]}]} */
int pscloud_garlic_json(const struct pscloud_garlic *g,char *out,size_t capacity);
/* Steps reported while a package is made: 1 unpacking a decrypted save, 2 opening an encrypted one. */
typedef void (*pscloud_garlic_progress)(int step,unsigned slot,unsigned slots);
/* The saves `only` ("A,B", source names) of profile copy `group` as a portable package, in
 * memory. version: GAME_VERSION to record. Encrypted containers are copied into work (a folder
 * of root) and opened there; one made on another PS5 cannot be opened. account receives the
 * saves' account ("" when unknown); the saves must not belong to different accounts. */
int pscloud_garlic_package(int fd,const struct pscloud_garlic *g,unsigned group,const char *only,
                          const char *root,const char *version,unsigned firmware,
                          pscloud_garlic_progress progress,unsigned char **package,size_t *size,char account[17]);
/* 1 when the archive's container could not be opened because its key belongs to another PS5. */
int pscloud_garlic_foreign(void);
const char *pscloud_garlic_error(void);
#endif
