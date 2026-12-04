/* GarlicMgr save archives: see garlic.h. */
#ifndef __FreeBSD__
#define _POSIX_C_SOURCE 200809L
#endif
#include "garlic.h"
#include "restore.h"
#include "managed.h"
#include "mount.h"
#include "appmeta.h"
#include "log.h"
#include <sys/stat.h>
#include <sys/file.h>
#include <fcntl.h>
#include <unistd.h>
#include <dirent.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <zlib.h>
#include <openssl/evp.h>

#define PACKAGE_LIMIT (512U*1024U*1024U)
#define CENTRAL_LIMIT (64U*1024U*1024U)
#define SFO_LIMIT (64U*1024U)
#define SLOT_FILES 4096

struct pscloud_garlic_entry {
    char path[512];             /* inside the slot ("" for an encrypted container) */
    unsigned slot;
    unsigned method;
    uint32_t crc;
    unsigned long long offset,stored,size; /* local header, compressed, uncompressed */
};

static char garlic_error[240];
static int garlic_foreign_key;
const char *pscloud_garlic_error(void) {return garlic_error;}
int pscloud_garlic_foreign(void) {return garlic_foreign_key;}
static void fail(const char *format,...) {
    va_list args;va_start(args,format);vsnprintf(garlic_error,sizeof garlic_error,format,args);va_end(args);
    pscloud_log("ERROR","GarlicMgr archive: %s",garlic_error);
}

static unsigned u16(const unsigned char *p) {return p[0]|((unsigned)p[1]<<8);}
static uint32_t u32(const unsigned char *p) {return u16(p)|((uint32_t)u16(p+2)<<16);}
static unsigned long long u64(const unsigned char *p) {return u32(p)|((unsigned long long)u32(p+4)<<32);}
static void put16(unsigned char *p,unsigned v) {p[0]=(unsigned char)v;p[1]=(unsigned char)(v>>8);}
static void put32(unsigned char *p,uint32_t v) {put16(p,v&0xffff);put16(p+2,v>>16);}
static int read_at(int fd,void *buffer,size_t size,unsigned long long offset) {
    size_t at=0;
    while(at<size) {ssize_t n=pread(fd,(char *)buffer+at,size-at,(off_t)(offset+at));if(n<0&&errno==EINTR)continue;if(n<=0)return -1;at+=(size_t)n;}
    return 0;
}

/* ---- param.sfo ---- */
/* The value of one field, NULL when absent or malformed. */
static const unsigned char *sfo_field(const unsigned char *sfo,size_t size,const char *name,uint32_t *length) {
    if(size<20||memcmp(sfo,"\0PSF",4))return NULL;
    uint32_t keys=u32(sfo+8),data=u32(sfo+12),count=u32(sfo+16);
    if(count>(size-20)/16||keys<20+(unsigned long long)count*16||keys>data||data>size)return NULL;
    for(uint32_t i=0;i<count;i++) {
        const unsigned char *e=sfo+20+16*i;unsigned long long key=(unsigned long long)keys+u16(e),value=(unsigned long long)data+u32(e+12);uint32_t n=u32(e+4);
        if(key>=data||value>size||n>size-value)return NULL;
        size_t room=(size_t)(data-key),wanted=strlen(name);
        if(wanted<room&&!memcmp(sfo+key,name,wanted)&&!sfo[key+wanted]) {*length=n;return sfo+value;}
    }
    return NULL;
}
static void sfo_text(const unsigned char *sfo,size_t size,const char *name,char *out,size_t capacity) {
    uint32_t n=0;const unsigned char *v=sfo_field(sfo,size,name,&n);out[0]=0;if(!v)return;
    size_t k=0;for(uint32_t i=0;i<n&&v[i]&&k+1<capacity;i++)out[k++]=(char)v[i];out[k]=0;
}
static void read_sfo(struct pscloud_garlic_slot *s,const unsigned char *sfo,size_t size) {
    uint32_t n=0;const unsigned char *v=sfo_field(sfo,size,"ACCOUNT_ID",&n);
    if(!v||n!=8)return; /* a zero placeholder or another format: the owner stays unknown */
    s->has_sfo=1;snprintf(s->account,sizeof s->account,"%016llx",u64(v));
    if((v=sfo_field(sfo,size,"USER_ID",&n))&&n>=4)s->user=u32(v);
    else if((v=sfo_field(sfo,size,"PARAMS",&n))&&n>=8)s->user=u32(v+4);
    sfo_text(sfo,size,"TITLE_ID",s->title,sizeof s->title);
    sfo_text(sfo,size,"SAVEDATA_DIRECTORY",s->directory,sizeof s->directory);
    sfo_text(sfo,size,"MAINTITLE",s->main_title,sizeof s->main_title);
    sfo_text(sfo,size,"SUBTITLE",s->sub_title,sizeof s->sub_title);
    if((v=sfo_field(sfo,size,"SAVEDATA_BLOCKS",&n))&&n==8&&u64(v)&&u64(v)<=PACKAGE_LIMIT/65536)s->capacity=u64(v)*65536;
}

/* ---- reading the archive ---- */
static int word(const char *p,size_t max) {if(!*p||strlen(p)>max)return 0;for(;*p;p++)if(!strchr("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-",*p))return 0;return 1;}
/* A relative path without empty, "." or ".." parts or control characters. */
static int safe_path(const char *p) {
    if(!*p||*p=='/'||strlen(p)>=512)return 0;
    const char *part=p;
    for(;;) {
        const char *end=strchr(part,'/');size_t n=end?(size_t)(end-part):strlen(part);
        if(!n||(n==1&&part[0]=='.')||(n==2&&part[0]=='.'&&part[1]=='.'))return 0;
        for(size_t i=0;i<n;i++)if((unsigned char)part[i]<32||part[i]==127||part[i]=='\\'||part[i]==':')return 0;
        if(!end)return 1;
        part=end+1;
    }
}
/* Files GarlicMgr adds beside a save for its own round trips; never game files. */
static int sidecar(const char *path) {
    static const char *names[]={"chives.json","PS5PARAM","PS5PARAM_SIZE","PS5KEY","PS5IMAGE"};
    for(unsigned i=0;i<sizeof names/sizeof names[0];i++)if(!strcasecmp(path,names[i]))return 1;
    return 0;
}
static int extract(int fd,const struct pscloud_garlic_entry *e,unsigned char **out,size_t limit) {
    *out=NULL;if(e->size>limit||e->stored>(unsigned long long)limit+65536)return -1;
    unsigned char header[30];if(read_at(fd,header,30,e->offset)||u32(header)!=0x04034b50)return -1;
    unsigned long long at=e->offset+30+u16(header+26)+u16(header+28);
    unsigned char *stored=malloc(e->stored?(size_t)e->stored:1),*data=e->method?malloc(e->size?(size_t)e->size:1):NULL;
    if(!stored||(e->method&&!data)||read_at(fd,stored,(size_t)e->stored,at)) {free(stored);free(data);return -1;}
    if(e->method) {
        z_stream z;memset(&z,0,sizeof z);int bad=inflateInit2(&z,-MAX_WBITS)!=Z_OK;
        if(!bad) {z.next_in=stored;z.avail_in=(uInt)e->stored;z.next_out=data;z.avail_out=(uInt)e->size;bad=inflate(&z,Z_FINISH)!=Z_STREAM_END||z.total_out!=e->size;inflateEnd(&z);}
        free(stored);if(bad) {free(data);return -1;}
    } else {data=stored;if(e->stored!=e->size) {free(data);return -1;}}
    if(crc32(0L,data,(uInt)e->size)!=e->crc) {free(data);return -1;}
    *out=data;return 0;
}
static int slot_of(struct pscloud_garlic *g,const char *name,int new_copy) {
    /* A save's files come together: the last slot of this name is the one being read, unless
     * the entry is a second copy of a file it already has. */
    if(!new_copy&&g->slot_count&&!strcmp(g->slots[g->slot_count-1].name,name))return (int)g->slot_count-1;
    if(g->slot_count>=PSCLOUD_GARLIC_SLOTS)return -1;
    struct pscloud_garlic_slot *s=&g->slots[g->slot_count];memset(s,0,sizeof *s);
    snprintf(s->name,sizeof s->name,"%s",name);s->backup=!strncmp(name,"sce_bu_",7);
    return (int)g->slot_count++;
}
void pscloud_garlic_free(struct pscloud_garlic *g) {free(g->entries);g->entries=NULL;g->entry_count=0;}
int pscloud_garlic_scan(int fd,struct pscloud_garlic *g) {
    memset(g,0,sizeof *g);garlic_error[0]=0;
    struct stat st;if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<22) {fail("This is not a ZIP archive");return -1;}
    unsigned long long size=(unsigned long long)st.st_size,tail=size<65557?size:65557;
    unsigned char *end=malloc((size_t)tail);if(!end||read_at(fd,end,(size_t)tail,size-tail)) {free(end);fail("The archive could not be read");return -1;}
    long found=-1;for(long i=(long)tail-22;i>=0;i--)if(u32(end+i)==0x06054b50) {found=i;break;}
    if(found<0) {free(end);fail("This is not a ZIP archive, or it is incomplete");return -1;}
    unsigned long long count=u16(end+found+10),central=u32(end+found+16),central_size=u32(end+found+12);
    unsigned long long eocd=size-tail+(unsigned long long)found;
    if(found>=20&&u32(end+found-20)==0x07064b50) { /* ZIP64: archives over 4 GiB or 65535 entries */
        unsigned char z[56];unsigned long long at=u64(end+found-12);
        if(read_at(fd,z,56,at)||u32(z)!=0x06064b50) {free(end);fail("The archive's ZIP64 directory is damaged");return -1;}
        count=u64(z+32);central_size=u64(z+40);central=u64(z+48);eocd=at;
    }
    free(end);
    if(count>PSCLOUD_GARLIC_FILES||central_size>CENTRAL_LIMIT||central>eocd||central_size>eocd-central) {fail("The archive's directory is damaged or too large");return -1;}
    unsigned char *cd=malloc(central_size?(size_t)central_size:1);
    g->entries=calloc(count?(size_t)count:1,sizeof *g->entries);
    if(!cd||!g->entries||read_at(fd,cd,(size_t)central_size,central)) {free(cd);pscloud_garlic_free(g);fail("The archive could not be read");return -1;}
    int bad=0,files=0,containers=0;size_t pos=0;
    for(unsigned long long i=0;!bad&&i<count;i++) {
        if(central_size-pos<46||u32(cd+pos)!=0x02014b50) {bad=1;fail("The archive's directory is damaged");break;}
        const unsigned char *c=cd+pos;unsigned flags=u16(c+8),method=u16(c+10),n=u16(c+28),x=u16(c+30),k=u16(c+32);
        if(46+(size_t)n+x+k>central_size-pos||!n||n>=512) {bad=1;fail("The archive's directory is damaged");break;}
        char name[512];memcpy(name,c+46,n);name[n]=0;
        struct pscloud_garlic_entry e;memset(&e,0,sizeof e);e.method=method;e.crc=u32(c+16);e.stored=u32(c+20);e.size=u32(c+24);e.offset=u32(c+42);
        for(const unsigned char *p=c+46+n,*q=p+x;q-p>=4;) { /* ZIP64 sizes and offset */
            unsigned id=u16(p),len=u16(p+2);const unsigned char *v=p+4;if((size_t)(q-v)<len)break;
            if(id==1) {const unsigned char *w=v;
                if(e.size==0xffffffffU&&w+8<=v+len) {e.size=u64(w);w+=8;}
                if(e.stored==0xffffffffU&&w+8<=v+len) {e.stored=u64(w);w+=8;}
                if(e.offset==0xffffffffU&&w+8<=v+len) {e.offset=u64(w);}
            }
            p=v+len;
        }
        pos+=46+(size_t)n+x+k;
        if(strlen(name)!=n) {bad=1;fail("An archive entry has an invalid name");break;}
        for(char *p=name;*p;p++)if(*p=='\\')*p='/';
        if(name[n-1]=='/')continue; /* folders */
        if(flags&1) {bad=1;fail("The archive is password protected; export it again without a password");break;}
        if(method!=0&&method!=8) {bad=1;fail("The archive uses a compression this PS5 cannot read (method %u); save it as a normal ZIP",method);break;}
        if(e.offset>=central||e.stored>central-e.offset) {bad=1;fail("The archive is damaged");break;}
        if(!safe_path(name)) {bad=1;fail("The archive holds an unsafe name: %.80s",name);break;}
        /* <TITLE>/sdimg_<SLOT>[/<file>], or sdimg_<SLOT>/<file> when the title folder was left out. */
        char *slash=strchr(name,'/'),*save=name,*rest=NULL;
        if(strncmp(name,"sdimg_",6)) {
            if(!slash) {bad=1;fail("%.80s is not a GarlicMgr save (expected <game>/sdimg_<save>)",name);break;}
            *slash=0;if(!pscloud_title_valid(name)) {
                if(strlen(name)==9&&!strncmp(name,"CUSA",4))fail("PS4 saves (%s) are not supported; PSSaveCloud moves PS5 saves",name);
                else fail("%.80s is not a GarlicMgr save (expected <game>/sdimg_<save>)",name);
                bad=1;break;
            }
            if(*g->title&&strcmp(g->title,name)) {bad=1;fail("The archive holds saves of two games (%s and %s)",g->title,name);break;}
            snprintf(g->title,sizeof g->title,"%s",name);save=slash+1;slash=strchr(save,'/');
        }
        if(strncmp(save,"sdimg_",6)) {
            size_t len=strlen(save);
            if(len>4&&!strcmp(save+len-4,".bin"))fail("PS4 save keys (%.80s) are not supported; PSSaveCloud moves PS5 saves",save);
            else fail("%.80s is not a GarlicMgr save (expected sdimg_<save>)",save);
            bad=1;break;
        }
        if(slash) {*slash=0;rest=slash+1;}
        const char *slot=save+6;
        if(!word(slot,63)) {bad=1;fail("Save name %.80s is not supported",slot);break;}
        if(rest) {
            files=1;if(sidecar(rest))continue;
            /* Another copy of a file this slot already has starts the next profile's copy. */
            int again=0;
            if(g->slot_count&&!strcmp(g->slots[g->slot_count-1].name,slot))
                for(unsigned j=0;j<g->entry_count&&!again;j++)again=g->entries[j].slot==g->slot_count-1&&!strcmp(g->entries[j].path,rest);
            int s=slot_of(g,slot,again);if(s<0) {bad=1;fail("The archive holds more than %u saves",PSCLOUD_GARLIC_SLOTS);break;}
            e.slot=(unsigned)s;snprintf(e.path,sizeof e.path,"%s",rest);
        } else {
            containers=1;int s=slot_of(g,slot,1);if(s<0) {bad=1;fail("The archive holds more than %u saves",PSCLOUD_GARLIC_SLOTS);break;}
            e.slot=(unsigned)s;
        }
        g->entries[g->entry_count++]=e;
    }
    free(cd);
    if(!bad&&files&&containers) {bad=1;fail("The archive mixes decrypted saves and encrypted containers");}
    if(!bad&&!g->slot_count) {bad=1;fail("The archive holds no saves");}
    if(bad) {pscloud_garlic_free(g);return -1;}
    g->kind=files?PSCLOUD_GARLIC_DECRYPTED:PSCLOUD_GARLIC_ENCRYPTED;
    /* Each slot's details: param.sfo (owner, names, size) and keystone, read now; sizes summed. */
    for(unsigned i=0;!bad&&i<g->entry_count;i++) {
        struct pscloud_garlic_entry *e=&g->entries[i];struct pscloud_garlic_slot *s=&g->slots[e->slot];
        if(g->kind==PSCLOUD_GARLIC_ENCRYPTED) {s->files=1;s->bytes=s->capacity=e->size;continue;}
        if(!strncmp(e->path,"sce_sys/",8)) {
            unsigned char *data=NULL;
            if(!strcmp(e->path,"sce_sys/param.sfo")) {if(extract(fd,e,&data,SFO_LIMIT)) {bad=1;fail("Metadata of save %s is damaged",s->name);break;}read_sfo(s,data,(size_t)e->size);}
            else if(!strcmp(e->path,"sce_sys/keystone")) {
                unsigned length=0;if(extract(fd,e,&data,4096)) {bad=1;fail("The game key of save %s is damaged",s->name);break;}
                s->has_keystone=EVP_Digest(data,(size_t)e->size,s->keystone_hash,&length,EVP_sha256(),NULL)&&length==32;
            }
            free(data);continue;
        }
        s->files++;s->bytes+=e->size;
    }
    if(bad) {pscloud_garlic_free(g);return -1;}
    for(unsigned i=0;i<g->slot_count;i++) {
        struct pscloud_garlic_slot *s=&g->slots[i];
        if(!*g->title&&s->has_sfo&&pscloud_title_valid(s->title))snprintf(g->title,sizeof g->title,"%s",s->title);
        if(!s->capacity) {unsigned long long c=(s->bytes+(1ULL<<20))&~((1ULL<<16)-1);s->capacity=c<(1ULL<<20)?(1ULL<<20):c;}
    }
    if(!*g->title) {pscloud_garlic_free(g);fail("The archive does not say which game it is for");return -1;}
    /* Profiles: in a decrypted archive by the account of each save; otherwise (and for saves
     * without readable metadata) a new profile starts where a save name comes round again. */
    unsigned run=0;char owners[PSCLOUD_GARLIC_SLOTS][32];unsigned owner_groups=0;
    for(unsigned i=0;i<g->slot_count;i++) {
        struct pscloud_garlic_slot *s=&g->slots[i];
        if(s->has_sfo) {
            char key[32];snprintf(key,sizeof key,"%s-%08x",s->account,(unsigned)s->user);unsigned j=0;
            while(j<owner_groups&&strcmp(owners[j],key))j++;
            if(j==owner_groups)snprintf(owners[owner_groups++],sizeof owners[0],"%s",key);
            s->group=j;continue;
        }
        for(unsigned j=0;j<i;j++)if(!g->slots[j].has_sfo&&g->slots[j].group==run+PSCLOUD_GARLIC_SLOTS&&!strcmp(g->slots[j].name,s->name)) {run++;break;}
        s->group=run+PSCLOUD_GARLIC_SLOTS; /* renumbered below, after the account groups */
    }
    for(unsigned i=0;i<g->slot_count;i++)if(g->slots[i].group>=PSCLOUD_GARLIC_SLOTS)g->slots[i].group=g->slots[i].group-PSCLOUD_GARLIC_SLOTS+owner_groups;
    for(unsigned i=0;i<g->slot_count;i++)if(g->slots[i].group+1>g->group_count)g->group_count=g->slots[i].group+1;
    /* Two copies of one save left in one profile: their owner cannot be told apart. */
    for(unsigned i=0;i<g->slot_count;i++)for(unsigned j=0;j<i;j++)
        if(g->slots[i].group==g->slots[j].group&&!strcmp(g->slots[i].name,g->slots[j].name)) {pscloud_garlic_free(g);fail("Save %s occurs twice for one profile; the archive cannot be split by profile",g->slots[i].name);return -1;}
    pscloud_log("INFO","GarlicMgr %s archive of %s: %u saves, %u profile(s)",g->kind==PSCLOUD_GARLIC_DECRYPTED?"decrypted":"encrypted",g->title,g->slot_count,g->group_count);
    return 0;
}

static size_t json_text(char *out,size_t capacity,const char *text) {
    size_t n=0;
    for(const unsigned char *p=(const unsigned char *)text;*p&&n+7<capacity;p++) {
        if(*p=='"'||*p=='\\') {out[n++]='\\';out[n++]=(char)*p;}
        else if(*p<32)n+=(size_t)snprintf(out+n,capacity-n,"\\u%04x",*p);
        else out[n++]=(char)*p;
    }
    out[n]=0;return n;
}
int pscloud_garlic_json(const struct pscloud_garlic *g,char *out,size_t capacity) {
    size_t n=0;int w=snprintf(out,capacity,"{\"kind\":\"%s\",\"title\":\"%s\",\"groups\":[",g->kind==PSCLOUD_GARLIC_DECRYPTED?"decrypted":"encrypted",g->title);
    if(w<0||(size_t)w>=capacity)return -1;
    n=(size_t)w;
    for(unsigned k=0;k<g->group_count;k++) {
        const struct pscloud_garlic_slot *first=NULL;
        for(unsigned i=0;i<g->slot_count&&!first;i++)if(g->slots[i].group==k&&g->slots[i].has_sfo)first=&g->slots[i];
        char user[9]="";if(first)snprintf(user,sizeof user,"%08x",(unsigned)first->user);
        w=snprintf(out+n,capacity-n,"%s{\"group\":%u,\"account_id\":\"%s\",\"user_id\":\"%s\",\"slots\":[",k?",":"",k,first?first->account:"",user);
        if(w<0||(size_t)w>=capacity-n)return -1;
        n+=(size_t)w;int any=0;
        for(unsigned i=0;i<g->slot_count;i++) {
            const struct pscloud_garlic_slot *s=&g->slots[i];if(s->group!=k)continue;
            char main_title[800],sub_title[800],key[17]="";json_text(main_title,sizeof main_title,s->main_title);json_text(sub_title,sizeof sub_title,s->sub_title);
            if(s->has_keystone)for(unsigned b=0;b<8;b++)snprintf(key+2*b,3,"%02x",s->keystone_hash[b]);
            w=snprintf(out+n,capacity-n,"%s{\"name\":\"%s\",\"backup\":%s,\"files\":%u,\"bytes\":%llu,\"account_id\":\"%s\",\"title\":\"%s\",\"main\":\"%s\",\"sub\":\"%s\",\"keystone\":\"%s\"}",
                any?",":"",s->name,s->backup?"true":"false",s->files,s->bytes,s->account,s->title,main_title,sub_title,key);
            if(w<0||(size_t)w>=capacity-n)return -1;
            n+=(size_t)w;any=1;
        }
        if(capacity-n<3)return -1;
        out[n++]=']';out[n++]='}';out[n]=0;
    }
    w=snprintf(out+n,capacity-n,"]}");return w<0||(size_t)w>=capacity-n?-1:0;
}

/* ---- the portable package ---- */
struct blob {char name[512];unsigned char *data;size_t size;};
struct content {struct blob *files;unsigned count;struct blob sys[3];unsigned char account[8];int has_account;};
static void content_free(struct content *c) {
    for(unsigned i=0;i<c->count;i++)free(c->files[i].data);
    for(unsigned i=0;i<3;i++)free(c->sys[i].data);
    free(c->files);memset(c,0,sizeof *c);
}
static int add_file(struct content *c,const char *name,unsigned char *data,size_t size) {
    if(!strncmp(name,"sce_sys/",8)) {
        static const char *keep[]={"param.sfo","keystone","icon0.png"};
        for(unsigned i=0;i<3;i++)if(!strcmp(name+8,keep[i])) {free(c->sys[i].data);snprintf(c->sys[i].name,sizeof c->sys[i].name,"%s",keep[i]);c->sys[i].data=data;c->sys[i].size=size;return 0;}
        free(data);return 0; /* other system files stay with the receiving save */
    }
    if(sidecar(name)) {free(data);return 0;}
    if(c->count>=SLOT_FILES) {free(data);fail("A save holds more than %u files",SLOT_FILES);return -1;}
    struct blob *b=&c->files[c->count++];snprintf(b->name,sizeof b->name,"%s",name);b->data=data;b->size=size;return 0;
}
static int by_name(const void *a,const void *b) {return strcmp(((const struct blob *)a)->name,((const struct blob *)b)->name);}
/* Stored ZIP, written the way the sharing engine reads it back (no extras, no attributes). */
struct buffer {unsigned char *data;size_t size,capacity;int bad;};
static void append(struct buffer *b,const void *data,size_t size) {
    if(b->bad)return;
    if(size>PACKAGE_LIMIT||b->size>PACKAGE_LIMIT-size) {b->bad=1;return;}
    if(b->size+size>b->capacity) {size_t want=b->capacity?b->capacity:65536;while(want<b->size+size)want*=2;unsigned char *p=realloc(b->data,want);if(!p) {b->bad=1;return;}b->data=p;b->capacity=want;}
    memcpy(b->data+b->size,data,size);b->size+=size;
}
static int zip_build(const struct blob *items,unsigned count,struct buffer *out) {
    memset(out,0,sizeof *out);
    uint32_t *offsets=calloc(count?count:1,sizeof *offsets),*crcs=calloc(count?count:1,sizeof *crcs);
    if(!offsets||!crcs) {free(offsets);free(crcs);return -1;}
    for(unsigned i=0;i<count&&!out->bad;i++) {
        unsigned char h[30]={0};size_t n=strlen(items[i].name);crcs[i]=(uint32_t)crc32(0L,items[i].data,(uInt)items[i].size);
        if(out->size>0xffffffffU||items[i].size>0xffffffffU) {out->bad=1;break;}
        offsets[i]=(uint32_t)out->size;
        put32(h,0x04034b50);put16(h+4,20);put32(h+14,crcs[i]);put32(h+18,(uint32_t)items[i].size);put32(h+22,(uint32_t)items[i].size);put16(h+26,(unsigned)n);
        append(out,h,30);append(out,items[i].name,n);append(out,items[i].data,items[i].size);
    }
    size_t central=out->size;
    for(unsigned i=0;i<count&&!out->bad;i++) {
        unsigned char h[46]={0};size_t n=strlen(items[i].name);
        put32(h,0x02014b50);put16(h+4,20);put16(h+6,20);put32(h+16,crcs[i]);put32(h+20,(uint32_t)items[i].size);put32(h+24,(uint32_t)items[i].size);put16(h+28,(unsigned)n);put32(h+42,offsets[i]);
        append(out,h,46);append(out,items[i].name,n);
    }
    unsigned char e[22]={0};put32(e,0x06054b50);put16(e+8,count);put16(e+10,count);
    if(out->size>0xffffffffU)out->bad=1;
    put32(e+12,(uint32_t)(out->size-central));put32(e+16,(uint32_t)central);append(out,e,22);
    free(offsets);free(crcs);
    if(out->bad||count>65535) {free(out->data);memset(out,0,sizeof *out);return -1;}
    return 0;
}
static int hex_sha256(const unsigned char *data,size_t size,char hex[65]) {
    unsigned char d[32];unsigned n=0;if(!EVP_Digest(data,size,d,&n,EVP_sha256(),NULL)||n!=32)return -1;
    for(unsigned i=0;i<32;i++)snprintf(hex+2*i,3,"%02x",d[i]);
    return 0;
}

/* A mounted save's files, read into memory; symbolic links and special files are refused. */
static int read_tree(int dir,const char *prefix,unsigned depth,struct content *c,size_t *total) {
    if(depth>32)return -1;
    int scan=openat(dir,".",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);DIR *d=scan<0?NULL:fdopendir(scan);if(!d) {if(scan>=0)close(scan);return -1;}
    struct dirent *e;int bad=0;
    while(!bad&&(e=readdir(d))) {
        if(!strcmp(e->d_name,".")||!strcmp(e->d_name,".."))continue;
        char name[512];if(snprintf(name,sizeof name,"%s%s%s",prefix,*prefix?"/":"",e->d_name)>=(int)sizeof name) {bad=1;break;}
        struct stat st;if(fstatat(dir,e->d_name,&st,AT_SYMLINK_NOFOLLOW)) {bad=1;break;}
        if(S_ISDIR(st.st_mode)) {int child=openat(dir,e->d_name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);bad=child<0||read_tree(child,name,depth+1,c,total);if(child>=0)close(child);continue;}
        if(!S_ISREG(st.st_mode)||!safe_path(name)||(size_t)st.st_size>PACKAGE_LIMIT-*total) {bad=1;break;}
        int fd=openat(dir,e->d_name,O_RDONLY|O_NOFOLLOW);unsigned char *data=malloc(st.st_size?(size_t)st.st_size:1);
        bad=fd<0||!data||read_at(fd,data,(size_t)st.st_size,0);if(fd>=0)close(fd);
        if(bad) {free(data);break;}
        *total+=(size_t)st.st_size;bad=add_file(c,name,data,(size_t)st.st_size);
    }
    closedir(d);return bad?-1:0;
}
/* An encrypted container, opened on a copy: the sealed key works only on the PS5 that made it. */
static int open_container(int fd,const struct pscloud_garlic_entry *e,const char *root,const char *slot,struct content *c,size_t *total) {
    int parent=pscloud_open_directory(root),lock=-1,work=-1,marker=0,result=-1;
    char id[33],folder[80],image[1600],mount[1600];struct pscloud_mount_state state={0};
    if(parent<0||pscloud_random_id(id)) {fail("The work folder could not be opened");goto done;}
    lock=openat(parent,".mount.lock",O_CREAT|O_RDWR|O_NOFOLLOW,0600);
    if(lock<0||flock(lock,LOCK_EX|LOCK_NB)||pscloud_active_marker(parent)||pscloud_no_foreign_mount()) {fail("A save is mounted or another save operation is active; close the game and retry");goto done;}
    snprintf(folder,sizeof folder,"garlic-open-%s",id);
    if(mkdirat(parent,folder,0700)||(work=openat(parent,folder,O_RDONLY|O_DIRECTORY|O_NOFOLLOW))<0) {fail("The work folder could not be made");goto done;}
    snprintf(image,sizeof image,"%s/%s/image.img",root,folder);snprintf(mount,sizeof mount,"%s/%s/mount",root,folder);
    {
        unsigned char header[30];int out=-1,bad=read_at(fd,header,30,e->offset)||u32(header)!=0x04034b50||e->method!=0||e->stored!=e->size;
        unsigned long long at=e->offset+30+(bad?0:u16(header+26)+u16(header+28)),left=e->size;
        if(!bad)out=openat(work,"image.img",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);
        unsigned char *chunk=malloc(1<<20);uLong crc=crc32(0L,Z_NULL,0);bad=bad||out<0||!chunk;
        while(!bad&&left) {size_t n=left>(1<<20)?(1<<20):(size_t)left;bad=read_at(fd,chunk,n,at)||write(out,chunk,n)!=(ssize_t)n;crc=crc32(crc,chunk,(uInt)n);at+=n;left-=n;}
        if(!bad&&crc!=e->crc)bad=1;
        if(out>=0) {if(fsync(out))bad=1;close(out);}
        free(chunk);
        if(bad) {fail("Save container %s in the archive is damaged or compressed",slot);goto done;}
    }
    if(mkdirat(work,"mount",0700)) {fail("The work folder could not be made");goto done;}
    {int m=openat(parent,".mount-active",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);int bad=m<0||write(m,mount,strlen(mount))!=(ssize_t)strlen(mount)||fsync(m);if(m>=0)close(m);if(bad) {fail("The work folder could not be marked");goto done;}marker=1;}
    if(pscloud_mount_begin(&state)) {fail("PSSaveCloud could not get the rights to open a save");goto done;}
    if(pscloud_mount_copy(&state,image,mount)) {
        garlic_foreign_key=1;
        fail("Save %s could not be opened: this encrypted archive (_saves.zip) was made on another PS5. Export the saves with \"Export All Decrypted\" in GarlicMgr (_saves_dec.zip) and upload that",slot);goto done;
    }
    {
        const char *payload=mount;
#ifdef PSCLOUD_HOST_TEST
        char fixture[1800];const char *fixtures=getenv("PSCLOUD_TEST_GARLIC_IMAGES");
        if(fixtures) {snprintf(fixture,sizeof fixture,"%s/%s",fixtures,slot);payload=fixture;}
#endif
        int dir=pscloud_open_directory(payload);int bad=dir<0||read_tree(dir,"",0,c,total);if(dir>=0)close(dir);
        if(bad)fail("The files of save %s could not be read",slot);
        if(pscloud_mount_end(&state,mount)) {fail("Save %s could not be closed again; restart the PS5 before retrying",slot);goto done;}
        if(bad)goto done;
    }
    result=0;
done:
    if(state.credentials_saved&&pscloud_mount_leave(&state))result=-1;
    if(marker&&!state.mounted) {(void)unlinkat(parent,".mount-active",0);if(work>=0) {(void)unlinkat(work,"image.img",0);(void)unlinkat(work,"mount",AT_REMOVEDIR);}(void)unlinkat(parent,folder,AT_REMOVEDIR);}
    else if(!marker&&work>=0) {(void)unlinkat(work,"image.img",0);(void)unlinkat(work,"mount",AT_REMOVEDIR);(void)unlinkat(parent,folder,AT_REMOVEDIR);}
    if(work>=0)close(work);
    if(lock>=0)close(lock);
    if(parent>=0)close(parent);
    return result;
}
static int listed(const char *only,const char *name) {
    size_t n=strlen(name);
    for(const char *p=only;*p;) {const char *end=strchr(p,',');size_t k=end?(size_t)(end-p):strlen(p);if(k==n&&!strncmp(p,name,n))return 1;if(!end)break;p=end+1;}
    return 0;
}
int pscloud_garlic_package(int fd,const struct pscloud_garlic *g,unsigned group,const char *only,const char *root,const char *version,unsigned firmware,
                          pscloud_garlic_progress progress,unsigned char **package,size_t *size,char account[17]) {
    *package=NULL;*size=0;account[0]=0;garlic_error[0]=0;garlic_foreign_key=0;
    unsigned chosen[PSCLOUD_GARLIC_SLOTS],count=0;
    if(group>=g->group_count||!only||!*only||!*version||strlen(version)>31||strspn(version,"0123456789.abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_-")!=strlen(version)) {fail("Choose the saves to write");return -1;}
    for(const char *p=only;*p;) {
        const char *end=strchr(p,',');size_t k=end?(size_t)(end-p):strlen(p);char name[64];
        if(!k||k>=sizeof name) {fail("Invalid save choice");return -1;}
        memcpy(name,p,k);name[k]=0;unsigned i=0;
        while(i<g->slot_count&&!(g->slots[i].group==group&&!strcmp(g->slots[i].name,name)))i++;
        if(i==g->slot_count) {fail("The archive has no save %s for this profile",name);return -1;}
        for(unsigned j=0;j<count;j++)if(chosen[j]==i) {fail("Save %s is chosen twice",name);return -1;}
        chosen[count++]=i;if(!end)break;p=end+1;
    }
    struct content *contents=calloc(count,sizeof *contents);struct blob *outer=calloc(2*count+1,sizeof *outer);
    struct buffer *zips=calloc(2*count,sizeof *zips);int bad=!contents||!outer||!zips;size_t total=0;
    for(unsigned k=0;!bad&&k<count;k++) {
        const struct pscloud_garlic_slot *s=&g->slots[chosen[k]];struct content *c=&contents[k];
        c->files=calloc(SLOT_FILES,sizeof *c->files);if(!c->files) {bad=1;break;}
        if(progress)progress(g->kind==PSCLOUD_GARLIC_DECRYPTED?1:2,k+1,count);
        for(unsigned i=0;!bad&&i<g->entry_count;i++) {
            const struct pscloud_garlic_entry *e=&g->entries[i];if(e->slot!=chosen[k])continue;
            if(g->kind==PSCLOUD_GARLIC_ENCRYPTED) {bad=open_container(fd,e,root,s->name,c,&total);continue;}
            unsigned char *data=NULL;
            if(e->size>PACKAGE_LIMIT-total||extract(fd,e,&data,PACKAGE_LIMIT-total)) {bad=1;fail(e->size>PACKAGE_LIMIT-total?"The chosen saves are larger than 512 MiB; choose fewer at a time":"File %s of save %s in the archive is damaged",e->path,s->name);break;}
            total+=(size_t)e->size;bad=add_file(c,e->path,data,(size_t)e->size);
        }
        if(bad)break;
        if(!c->sys[0].data||!c->sys[1].data) {bad=1;fail("Save %s has no game details (sce_sys/param.sfo and keystone)",s->name);break;}
        uint32_t n=0;const unsigned char *v=sfo_field(c->sys[0].data,c->sys[0].size,"ACCOUNT_ID",&n);
        if(v&&n==8) {
            char hex[17];snprintf(hex,sizeof hex,"%016llx",u64(v));
            if(*account&&strcmp(account,hex)) {bad=1;fail("The chosen saves belong to different accounts (%s and %s); choose one profile's saves",account,hex);break;}
            snprintf(account,17,"%s",hex);
        }
        qsort(c->files,c->count,sizeof *c->files,by_name);
        bad=zip_build(c->files,c->count,&zips[k]);
        struct blob sys[3];unsigned m=0;for(unsigned i=0;i<3;i++)if(c->sys[i].data)sys[m++]=c->sys[i];
        if(!bad)bad=zip_build(sys,m,&zips[count+k]);
        if(bad&&!*garlic_error)fail("Save %s could not be prepared",s->name);
        content_free(c);
    }
    if(!bad) {
        char *manifest=malloc(30000);int length=manifest?snprintf(manifest,30000,"FORMAT=PSCLOUD_PORTABLE_GAME_V2\nTITLE=%s\nSOURCE_FIRMWARE=%08x\nGAME_VERSION=%s\nSLOTS=%u\n",g->title,firmware,version,count):-1;
        for(unsigned k=0;length>0&&k<count;k++) {
            char hash[65];if(hex_sha256(zips[k].data,zips[k].size,hash)) {length=-1;break;}
            const struct pscloud_garlic_slot *s=&g->slots[chosen[k]];unsigned long long capacity=s->capacity<0x860?0x860:s->capacity;
            int w=snprintf(manifest+length,30000-(size_t)length,"SLOT=%u:%s:%llu:%s\n",k,s->name,capacity,hash);if(w<0||w>=30000-length) {length=-1;break;}length+=w;
        }
        for(unsigned k=0;length>0&&k<count;k++) {
            char hash[65];if(hex_sha256(zips[count+k].data,zips[count+k].size,hash)) {length=-1;break;}
            int w=snprintf(manifest+length,30000-(size_t)length,"SYS=%u:%s\n",k,hash);if(w<0||w>=30000-length) {length=-1;break;}length+=w;
        }
        if(length<=0) {bad=1;fail("Too many saves chosen at once");}
        else {
            snprintf(outer[0].name,sizeof outer[0].name,"manifest.txt");outer[0].data=(unsigned char *)manifest;outer[0].size=(size_t)length;
            for(unsigned k=0;k<count;k++) {
                snprintf(outer[k+1].name,sizeof outer[0].name,"slot-%u.zip",k);outer[k+1].data=zips[k].data;outer[k+1].size=zips[k].size;
                snprintf(outer[count+k+1].name,sizeof outer[0].name,"sys-%u.zip",k);outer[count+k+1].data=zips[count+k].data;outer[count+k+1].size=zips[count+k].size;
            }
            struct buffer result;
            if(zip_build(outer,2*count+1,&result)) {bad=1;fail("The chosen saves are larger than 512 MiB; choose fewer at a time");}
            else {*package=result.data;*size=result.size;}
        }
        free(manifest);
    }
    for(unsigned k=0;contents&&k<count;k++)content_free(&contents[k]);
    for(unsigned k=0;zips&&k<2*count;k++)free(zips[k].data);
    free(contents);free(outer);free(zips);
    if(bad) {free(*package);*package=NULL;*size=0;return -1;}
    pscloud_log("INFO","GarlicMgr saves of %s prepared: %u save(s), %zu bytes, account %s",g->title,count,*size,*account?account:"unknown");
    (void)listed;
    return 0;
}
