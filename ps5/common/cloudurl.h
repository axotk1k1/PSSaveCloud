#ifndef PSCLOUD_CLOUDURL_H
#define PSCLOUD_CLOUDURL_H
#include <string.h>
#include <strings.h>
/* Which cloud addresses PSSaveCloud talks to: https:// anywhere, with the certificate
 * checked; plain http:// only inside the home network, that is a private IPv4 address
 * (10/8, 172.16/12, 192.168/16, 127/8) or a *.local name. Plain HTTP carries the password
 * and the saves unencrypted, so anything that is not clearly local is refused. */
static inline int pscloud_host_is_local(const char *host,size_t n) {
    unsigned part[4]={0},count=0;size_t i=0;
    while(count<4) {
        size_t start=i;unsigned v=0;
        while(i<n&&host[i]>='0'&&host[i]<='9'&&i-start<3)v=v*10+(unsigned)(host[i++]-'0');
        if(i==start||v>255||(i-start>1&&host[start]=='0'))break; /* 010 is octal to some */
        part[count++]=v;
        if(count<4) {if(i>=n||host[i]!='.')break;i++;}
    }
    if(count==4&&i==n)return part[0]==10||part[0]==127||(part[0]==192&&part[1]==168)||(part[0]==172&&part[1]>=16&&part[1]<=31);
    if(n<7||strncasecmp(host+n-6,".local",6))return 0;
    for(i=0;i<n;i++) {
        char c=host[i];
        if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='-'||c=='.'))return 0;
        if(c=='.'&&(!i||host[i-1]=='.'))return 0;
    }
    return 1;
}
/* Only the scheme and the host are looked at: 1 plain http:// to a local host. A user name,
 * an escaped or a bracketed host makes it not local. */
static inline int pscloud_url_local_http(const char *url) {
    if(strncmp(url,"http://",7))return 0;
    const char *host=url+7;size_t authority=strcspn(host,"/"),n=0;
    while(n<authority&&host[n]!=':')n++;
    if(n<authority) { /* port: 1 to 65535 */
        unsigned long port=0;size_t i=n+1;if(i==authority||authority-i>5)return 0;
        for(;i<authority;i++) {if(host[i]<'0'||host[i]>'9')return 0;port=port*10+(unsigned long)(host[i]-'0');}
        if(!port||port>65535)return 0;
    }
    return pscloud_host_is_local(host,n);
}
/* A server address: 1 accepted, 0 not an address, -1 plain http outside the home network. */
static inline int pscloud_url_check(const char *url) {
    if(strchr(url,'?')||strchr(url,'#'))return 0;
    if(!strncmp(url,"https://",8))return url[8]&&url[8]!='/';
    if(strncmp(url,"http://",7)||!url[7]||url[7]=='/')return 0;
    for(const char *c=url;*c;c++)if((unsigned char)*c<=32||*c==127||*c=='\\')return 0;
    return pscloud_url_local_http(url)?1:-1;
}
/* For CURLOPT_PROTOCOLS_STR: the one protocol a request to this URL may use. */
static inline const char *pscloud_url_protocols(const char *url) {
    return pscloud_url_local_http(url)?"http":"https";
}
#endif
