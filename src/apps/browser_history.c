#include "browser_history.h"
#include "service.h"
#include <stdio.h>
#include <string.h>
#include <strings.h>

#define MAX_HISTORY 32
#define MAX_ORIGIN 256
static char history[MAX_HISTORY][MAX_ORIGIN];
static unsigned count;
static const char *const defaults[]={
    "https://www.google.com","https://www.youtube.com","https://www.wikipedia.org",
    "https://github.com","https://duckduckgo.com",NULL
};

void browser_history_load(void){
    count=0;
    FILE *f=fopen(service_path("browser-history.txt"),"r");
    if(!f)return;
    while(count<MAX_HISTORY&&fgets(history[count],MAX_ORIGIN,f)){
        size_t n=strcspn(history[count],"\r\n");
        if(n==MAX_ORIGIN-1&&history[count][n-1]!='\n'){
            int c;while((c=fgetc(f))!=EOF&&c!='\n'){}continue;
        }
        history[count][n]=0;
        if(!strncmp(history[count],"https://",8)||!strncmp(history[count],"http://",7))count++;
    }
    fclose(f);
}
static const char *host_part(const char *s){
    if(!strncasecmp(s,"https://",8))s+=8;
    else if(!strncasecmp(s,"http://",7))s+=7;
    if(!strncasecmp(s,"www.",4))s+=4;
    return s;
}
static int matches(const char *candidate,const char *input){
    /* A manually entered scheme must never be changed by a suggestion. */
    if(strncasecmp(input,"http://",7)==0&&strncasecmp(candidate,"http://",7))return 0;
    if(strncasecmp(input,"https://",8)==0&&strncasecmp(candidate,"https://",8))return 0;
    const char *a=host_part(input),*b=host_part(candidate);
    size_t n=strlen(a);
    return n>0&&n<strlen(b)&&!strncasecmp(a,b,n);
}
const char *browser_history_suggest(const char *input){
    if(!input||!*input)return NULL;
    for(unsigned i=0;i<count;i++)if(matches(history[i],input))return history[i];
    for(unsigned i=0;defaults[i];i++)if(matches(defaults[i],input))return defaults[i];
    return NULL;
}
