#include "account_setup.h"
#include "service.h"
#include <stdio.h>
#include <string.h>
#include <unistd.h>

bool account_setup_take(char *url,size_t capacity){
    if(capacity<16)return false;
    char pending[4096],claimed[4096];
    snprintf(pending,sizeof(pending),"%s",service_path("account-open.txt"));
    snprintf(claimed,sizeof(claimed),"%s",service_path("account-open.claimed"));
    if(rename(pending,claimed)!=0)return false;
    FILE *file=fopen(claimed,"r");
    bool valid=false;
    if(file){
        if(fgets(url,capacity,file)){
            size_t n=strcspn(url,"\r\n");
            if(url[n]&&n>=8&&!strncmp(url,"https://",8)){
                url[n]=0;
                valid=true;
            }
        }
        fclose(file);
    }
    unlink(claimed);
    return valid;
}
