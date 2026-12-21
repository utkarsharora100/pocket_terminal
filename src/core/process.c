#define _DEFAULT_SOURCE
#include "process.h"
#include "service.h"
#include <sys/socket.h>
#include <sys/un.h>
#include <errno.h>
#include <fcntl.h>
#include <pty.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
extern char **environ;
static pid_t shell=-1,player=-1;
static int master=-1,escape_state;
static bool paused;
static char player_socket[108];
static char history[8192];
static size_t length;
static void append(char ch){
    if(length>=sizeof(history)-1){memmove(history,history+2048,length-2048);length-=2048;}
    history[length++]=ch;history[length]=0;
}
bool terminal_open(void){
    if(shell>0)return true;
    struct winsize size={.ws_row=8,.ws_col=39};
    shell=forkpty(&master,NULL,NULL,&size);
    if(shell==0){setenv("TERM","dumb",1);execl("/bin/sh","sh","-i",NULL);_exit(127);}
    if(shell<0)return false;
    fcntl(master,F_SETFL,O_NONBLOCK);fcntl(master,F_SETFD,FD_CLOEXEC);
    length=0;history[0]=0;escape_state=0;return true;
}
void terminal_send(const char *text){if(master>=0){size_t left=strlen(text);while(left){ssize_t n=write(master,text,left);if(n<=0)break;text+=n;left-=(size_t)n;}}}
bool terminal_poll(void){
    if(master<0)return false;
    char buf[512];ssize_t n;bool changed=false;
    while((n=read(master,buf,sizeof(buf)))>0){
        for(ssize_t i=0;i<n;i++){
            unsigned char c=(unsigned char)buf[i];
            if(escape_state==1){escape_state=c=='['?2:0;continue;}
            if(escape_state==2){if(c>=64&&c<=126)escape_state=0;continue;}
            if(c==27){escape_state=1;continue;}
            if(c=='\r')continue;
            if(c==8){if(length)history[--length]=0;continue;}
            if(c=='\n'||c=='\t'||c>=32)append((char)c);
        }
        changed=true;
    }
    if(waitpid(shell,NULL,WNOHANG)==shell){close(master);master=-1;shell=-1;append('\n');changed=true;}
    return changed;
}
const char *terminal_text(void){return history;}
void terminal_close(void){if(shell>0){kill(-shell,SIGHUP);kill(shell,SIGKILL);waitpid(shell,NULL,0);}if(master>=0)close(master);master=-1;shell=-1;}
bool player_active(void){
    if(player>0&&waitpid(player,NULL,WNOHANG)!=0){player=-1;paused=false;if(*player_socket)unlink(player_socket);}
    return player>0;
}
void player_stop(void){
    if(player_active()){kill(player,SIGKILL);waitpid(player,NULL,0);}
    if(*player_socket)unlink(player_socket);
    player=-1;paused=false;
}
bool player_play(const char *path){
    if(!path||!*path||path[0]=='-')return false;
    player_stop();
    char name[48];snprintf(name,sizeof(name),"mpv-%ld.sock",(long)getpid());
    const char *socket_path=service_path(name);if(strlen(socket_path)>=sizeof(player_socket))return false;
    snprintf(player_socket,sizeof(player_socket),"%s",socket_path);unlink(player_socket);
    char option[128];snprintf(option,sizeof(option),"--input-ipc-server=%s",player_socket);
    char *args[]={"mpv","--no-video","--audio-display=no","--no-terminal","--keep-open=no",option,"--",(char*)path,NULL};
    if(posix_spawnp(&player,"mpv",NULL,NULL,args,environ)){player=-1;return false;}
    return true;
}
bool player_pause(void){
    if(!player_active())return false;
    int fd=socket(AF_UNIX,SOCK_STREAM|SOCK_NONBLOCK,0);if(fd<0)return false;
    struct sockaddr_un addr={.sun_family=AF_UNIX};snprintf(addr.sun_path,sizeof(addr.sun_path),"%s",player_socket);
    if(connect(fd,(struct sockaddr*)&addr,sizeof(addr))!=0){close(fd);return false;}
    const char *cmd="{\"command\":[\"cycle\",\"pause\"]}\n";
    bool ok=send(fd,cmd,strlen(cmd),MSG_NOSIGNAL)==(ssize_t)strlen(cmd);close(fd);if(ok)paused=!paused;return ok;
}
