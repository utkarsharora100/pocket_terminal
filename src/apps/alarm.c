#define _POSIX_C_SOURCE 200809L
#include "ui.h"
#include "apps.h"
#include "assets.h"
#include <fcntl.h>
#include <math.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define ALARM_MAX 12
static int alarms[ALARM_MAX],count;
static bool loaded,ringing;
static time_t last_minute=-1;
static pid_t audio=-1;
extern char **environ;

static void load(void){
    if(loaded)return;
    loaded=true;
    FILE *f=fopen(service_path("alarms.txt"),"r");if(!f)return;
    int minute;
    while(count<ALARM_MAX&&fscanf(f,"%d",&minute)==1){
        if(minute<0||minute>=1440)continue;
        bool duplicate=false;for(int i=0;i<count;i++)if(alarms[i]==minute)duplicate=true;
        if(!duplicate)alarms[count++]=minute;
    }
    fclose(f);
}
static bool save(void){
    char path[4096],tmp[4096];
    snprintf(path,sizeof(path),"%s",service_path("alarms.txt"));
    int n=snprintf(tmp,sizeof(tmp),"%s.tmp",path);if(n<0||(size_t)n>=sizeof(tmp))return false;
    int fd=open(tmp,O_WRONLY|O_CREAT|O_TRUNC,0600);if(fd<0)return false;
    FILE *f=fdopen(fd,"w");if(!f){close(fd);unlink(tmp);return false;}
    bool ok=true;
    for(int i=0;i<count;i++)if(fprintf(f,"%d\n",alarms[i])<0)ok=false;
    if(fflush(f)||fsync(fd))ok=false;
    if(fclose(f))ok=false;
    if(ok&&rename(tmp,path)==0)return true;
    unlink(tmp);return false;
}
static void le(FILE *f,unsigned value,unsigned bytes){
    for(unsigned i=0;i<bytes;i++){fputc(value&255,f);value>>=8;}
}
static bool tone(void){
    /* Original two-note chime, repeated by the local audio player. */
    const int rate=16000,samples=rate*2;
    FILE *f=fopen(service_path("alarm.wav"),"wb");if(!f)return false;
    fwrite("RIFF",1,4,f);le(f,36+samples*2,4);fwrite("WAVEfmt ",1,8,f);
    le(f,16,4);le(f,1,2);le(f,1,2);le(f,rate,4);le(f,rate*2,4);le(f,2,2);le(f,16,2);
    fwrite("data",1,4,f);le(f,samples*2,4);
    for(int i=0;i<samples;i++){
        double t=(double)i/rate,part=fmod(t,.5),amp=part<.35?5000*sin(3.141592653589793*part/.35):0;
        double hz=t<.5?660:880;int v=t<1?(int)(amp*sin(6.283185307179586*hz*t)):0;
        le(f,(unsigned)(unsigned short)v,2);
    }
    bool ok=!ferror(f);if(fclose(f))ok=false;return ok;
}
static void ring(void){
    ringing=true;
    if(!tone())return;
    char path[4096];snprintf(path,sizeof(path),"%s",service_path("alarm.wav"));
    char *argv[]={"mpv","--no-video","--no-terminal","--loop-file=inf","--",path,NULL};
    if(posix_spawnp(&audio,"mpv",NULL,NULL,argv,environ))audio=-1;
}
void alarm_shutdown(void){
    if(audio>0){kill(audio,SIGTERM);kill(audio,SIGKILL);waitpid(audio,NULL,0);audio=-1;}
    ringing=false;
}
static void dismiss(lv_event_t *e){(void)e;alarm_shutdown();ui_open(APP_ALARM);}
static void remove_alarm(lv_event_t *e){
    int index=(int)(intptr_t)lv_event_get_user_data(e);
    if(index<0||index>=count)return;
    int backup[ALARM_MAX];memcpy(backup,alarms,sizeof(alarms));int old=count;
    memmove(alarms+index,alarms+index+1,(size_t)(count-index-1)*sizeof(int));count--;
    if(!save()){memcpy(alarms,backup,sizeof(alarms));count=old;ui_output("Could not save alarm.");return;}
    ui_open(APP_ALARM);
}
static void add_text(const char *text){
    int h,m;char extra;
    if(strlen(text)!=5||text[2]!=':'||strspn(text,"0123456789")!=2||strspn(text+3,"0123456789")!=2||sscanf(text,"%2d:%2d%c",&h,&m,&extra)!=2||h<0||h>23||m<0||m>59){
        ui_output("Use HH:MM, 24-hour time.");return;
    }
    int minute=h*60+m;for(int i=0;i<count;i++)if(alarms[i]==minute){ui_output("Alarm already set.");return;}
    if(count>=ALARM_MAX){ui_output("Alarm limit reached.");return;}
    alarms[count++]=minute;if(!save()){count--;ui_output("Could not save alarm.");return;}
    ui_open(APP_ALARM);
}
static void add(lv_event_t *e){(void)e;ui_prompt("Daily alarm HH:MM","07:00",false,add_text);}
void alarm_open(void){
    load();
    ui_button(ui_body(),"Add alarm",2,2,122,25,add,NULL);
    ui_button(ui_body(),"Dismiss",126,2,122,25,dismiss,NULL);
    if(ringing){ui_output_image("Alarm ringing! Tap Dismiss.",&moss_alarm);return;}
    if(!count){ui_output_image("No alarms. Add a daily alarm; Moss must remain open.",&moss_alarm);return;}
    lv_obj_t *list=lv_obj_create(ui_body());lv_obj_remove_style_all(list);lv_obj_set_pos(list,2,29);lv_obj_set_size(list,246,72);
    lv_obj_add_flag(list,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_scroll_dir(list,LV_DIR_VER);
    for(int i=0;i<count;i++){
        char label[32];snprintf(label,sizeof(label),"%02d:%02d daily",alarms[i]/60,alarms[i]%60);
        ui_label(list,label,3,i*27,150,23);ui_button(list,"Remove",158,i*27,86,25,remove_alarm,(void*)(intptr_t)i);
    }
}
void alarm_poll(void){
    load();
    if(audio>0&&waitpid(audio,NULL,WNOHANG)==audio)audio=-1;
    time_t now=time(NULL),minute=now/60;
    if(minute==last_minute)return;
    last_minute=minute;struct tm local;
    if(!localtime_r(&now,&local)||ringing)return;
    for(int i=0;i<count;i++)if(alarms[i]==local.tm_hour*60+local.tm_min){
        ring();ui_open(APP_ALARM);break;
    }
}
