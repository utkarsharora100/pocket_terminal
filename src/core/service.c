#define _POSIX_C_SOURCE 200809L
#include "service.h"
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
extern char **environ;
static pid_t child=-1;
static int fd=-1;
static char output[16384];
static size_t used;
static service_done callback;
static time_t deadline;
bool service_busy(void){return child>0;}
const char *service_path(const char *name){
    static char path[4096];
    char dir[3500]; const char *state=getenv("SOLOMON_STATE"),*home=getenv("HOME");
    if(state&&*state) snprintf(dir,sizeof(dir),"%s",state);
    else snprintf(dir,sizeof(dir),"%s/.local/share/solomon",home?home:".");
    for(char *p=dir+1;*p;p++) if(*p=='/'){*p=0;mkdir(dir,0700);*p='/';}
    mkdir(dir,0700);snprintf(path,sizeof(path),"%s/%s",dir,name);return path;
}
bool service_start(service_done done,const char *action,const char *a,const char *b,const char *c){
    if(service_busy())return false;
    int p[2],input[2];if(pipe(p))return false;
    if(socketpair(AF_UNIX,SOCK_STREAM,0,input)){close(p[0]);close(p[1]);return false;}
    fcntl(p[0],F_SETFL,O_NONBLOCK);fcntl(p[0],F_SETFD,FD_CLOEXEC);
    posix_spawn_file_actions_t fa;posix_spawn_file_actions_init(&fa);
    posix_spawn_file_actions_adddup2(&fa,input[1],STDIN_FILENO);
    posix_spawn_file_actions_addclose(&fa,input[0]);posix_spawn_file_actions_addclose(&fa,input[1]);
    posix_spawn_file_actions_adddup2(&fa,p[1],STDOUT_FILENO);
    posix_spawn_file_actions_adddup2(&fa,p[1],STDERR_FILENO);
    posix_spawn_file_actions_addclose(&fa,p[0]);posix_spawn_file_actions_addclose(&fa,p[1]);
    posix_spawnattr_t attr;posix_spawnattr_init(&attr);
    posix_spawnattr_setflags(&attr,POSIX_SPAWN_SETPGROUP);posix_spawnattr_setpgroup(&attr,0);
    const char *script=getenv("SOLOMON_SERVICE");if(!script)script="services/solomon_service.py";
    char *argv[]={"python3",(char *)script,(char *)action,"--stdin",NULL};
    int error=posix_spawnp(&child,"python3",&fa,&attr,argv,environ);
    posix_spawn_file_actions_destroy(&fa);posix_spawnattr_destroy(&attr);close(p[1]);close(input[1]);
    if(error){close(input[0]);close(p[0]);child=-1;return false;}
    const char *values[]={a,b,c};
    for(int i=0;i<3&&values[i];i++){size_t left=strlen(values[i])+1;const char *cursor=values[i];while(left){ssize_t n=send(input[0],cursor,left,MSG_NOSIGNAL);if(n<0&&errno==EINTR)continue;if(n<=0)break;cursor+=n;left-=(size_t)n;}}
    close(input[0]);
    fd=p[0];used=0;output[0]=0;callback=done;deadline=time(NULL)+100;
    return true;
}
static void drain(void){
    char buf[1024];ssize_t n;
    while((n=read(fd,buf,sizeof(buf)))>0){
        size_t count=(size_t)n;if(count>sizeof(output)-1-used)count=sizeof(output)-1-used;
        memcpy(output+used,buf,count);used+=count;output[used]=0;
    }
}
void service_poll(void){
    if(child<0)return;
    drain();int status=0;
    if(time(NULL)>deadline){kill(-child,SIGKILL);}
    pid_t r=waitpid(child,&status,WNOHANG);
    if(r==0)return;
    drain();close(fd);fd=-1;child=-1;
    service_done done=callback;callback=NULL;
    if(done)done(r>0&&WIFEXITED(status)&&WEXITSTATUS(status)==0,used?output:"No response from service.");
}
void service_cancel(void){
    if(child>0){kill(-child,SIGKILL);while(waitpid(child,NULL,0)<0&&errno==EINTR){}close(fd);}
    child=-1;fd=-1;callback=NULL;
}

