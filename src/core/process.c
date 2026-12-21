#define _DEFAULT_SOURCE
#include "process.h"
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
bool player_active(void){if(player>0&&waitpid(player,NULL,WNOHANG)!=0){player=-1;paused=false;}return player>0;}
void player_stop(void){if(player_active()){kill(player,SIGKILL);waitpid(player,NULL,0);}player=-1;paused=false;}
bool player_play(const char *path){
    if(!path||!*path||path[0]=='-')return false;
    player_stop();
    char *args[]={"ffplay","-nodisp","-autoexit","-loglevel","error","-i",(char*)path,NULL};
    if(posix_spawnp(&player,"ffplay",NULL,NULL,args,environ)){player=-1;return false;}
    return true;
}
bool player_pause(void){if(!player_active())return false;paused=!paused;kill(player,paused?SIGSTOP:SIGCONT);return true;}
