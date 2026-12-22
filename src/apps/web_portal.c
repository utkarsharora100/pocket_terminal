#include "web_portal.h"
#include <string.h>
bool portal_url(char *out,size_t capacity,const char *prefix,const char *value){
    static const char hex[]="0123456789ABCDEF";
    size_t n=strlen(prefix);
    if(n>=capacity)return false;
    memcpy(out,prefix,n);
    for(const unsigned char *p=(const unsigned char *)value;*p;p++){
        unsigned char c=*p;
        bool plain=(c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='-'||c=='_'||c=='.'||c=='~';
        if(capacity-n<=(plain?1u:3u))return false;
        if(plain)out[n++]=(char)c;
        else{out[n++]='%';out[n++]=hex[c>>4];out[n++]=hex[c&15];}
    }
    out[n]=0;return true;
}
