#include "ui.h"
#include "apps.h"
#include "process.h"
#include "assets.h"
#include <stdio.h>
#include <string.h>
static char current_track[2048];
static const char *provider="local";
static void play(const char *path){
    if(player_play(path)){snprintf(current_track,sizeof(current_track),"%s",path);ui_status(">");ui_output("Player started. Audio output is handled by mpv.");}
    else {ui_status("!");ui_output("Cannot start mpv. Install mpv and enter an audio file or authorized stream URL.");}
}
static void enter(lv_event_t *e){(void)e;ui_prompt("Audio file or URL",current_track,false,play);}
static void pause(lv_event_t *e){(void)e;if(player_pause())ui_status("II");else ui_output("No local/stream playback process.");}
static void stop(lv_event_t *e){(void)e;player_stop();ui_status("");ui_output("Playback stopped.");}
static char tracks[20][512];static lv_obj_t *track_list;
static void track_click(lv_event_t *e){play(lv_event_get_user_data(e));}
static void library_result(bool ok,const char *text){
    if(!ok){ui_output(text);return;}
    if(track_list)lv_obj_delete(track_list);
    track_list=lv_obj_create(ui_body());lv_obj_remove_style_all(track_list);lv_obj_set_pos(track_list,2,29);lv_obj_set_size(track_list,246,72);
    lv_obj_set_style_bg_color(track_list,lv_color_white(),0);lv_obj_set_style_bg_opa(track_list,LV_OPA_COVER,0);
    lv_obj_add_flag(track_list,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_scroll_dir(track_list,LV_DIR_VER);
    const char *p=text;int i=0;
    while(*p&&i<20){size_t n=strcspn(p,"\n");if(n>511)n=511;memcpy(tracks[i],p,n);tracks[i][n]=0;
        if(tracks[i][0]=='/'){const char *name=strrchr(tracks[i],'/');ui_button(track_list,name?name+1:tracks[i],1,i*25,242,24,track_click,tracks[i]);}
        else ui_label(track_list,tracks[i],2,i*23,240,23);
        p+=strcspn(p,"\n");if(*p)p++;i++;
    }
}
static void library(lv_event_t *e){(void)e;if(track_list){lv_obj_delete(track_list);track_list=NULL;}ui_request_cb(library_result,"music-library",NULL,NULL,NULL);}
static void download_url(const char *url){ui_request("music-download",url,NULL,NULL);}
static void download(lv_event_t *e){(void)e;ui_prompt("Authorized audio URL","https://",false,download_url);}
static void remote_play(const char *uri){player_stop();ui_request(provider,"play",uri,NULL);}
static void remote_enter(lv_event_t *e){(void)e;ui_prompt(!strcmp(provider,"youtube")?"YouTube video ID or URL":"Spotify URI (blank resumes)","",false,remote_play);}
static void remote_command(lv_event_t *e){ui_request(provider,lv_event_get_user_data(e),NULL,NULL);}
static void select_provider(lv_event_t *e){provider=lv_event_get_user_data(e);ui_open(APP_MUSIC);}
static void volume(const char *value){ui_request(provider,"volume",value,NULL);}
static void volume_prompt(lv_event_t *e){(void)e;ui_prompt("Volume 0-100","50",false,volume);}
void music_open(void){
    track_list=NULL;
    if(strcmp(provider,"local")){
        ui_button(ui_body(),"Play",2,2,61,25,remote_enter,NULL);
        ui_button(ui_body(),"Pause",65,2,61,25,remote_command,"pause");
        ui_button(ui_body(),"Next",128,2,60,25,remote_command,"next");
        ui_button(ui_body(),"Now",190,2,58,25,remote_command,"now");
        ui_output(!strcmp(provider,"soloist")?"Spotify Soloist: local audio on the Pi. Start the daemon and pair once.":!strcmp(provider,"youtube")?"YouTube: official visible player on this Pi. Open it in Settings first.":"Spotify Web API: controls your existing Connect device.");
        return;
    }
    ui_button(ui_body(),"Play",2,2,61,25,enter,NULL);ui_button(ui_body(),"Pause",65,2,61,25,pause,NULL);
    ui_button(ui_body(),"Stop",128,2,60,25,stop,NULL);ui_button(ui_body(),"Files",190,2,58,25,library,NULL);
    const lv_image_dsc_t *art=!strcmp(ui_theme(),"Rain")?&moss_rain:!strcmp(ui_theme(),"Moon")?&moss_moon:&moss_forest;
    ui_output_image("Local music and authorized streams with mpv. App actions: providers and downloads.",art);
}
void music_menu(void){
    ui_open(APP_MUSIC);
    lv_obj_t *bar=lv_obj_create(ui_body());lv_obj_remove_style_all(bar);lv_obj_set_pos(bar,0,0);lv_obj_set_size(bar,250,28);
    lv_obj_set_style_bg_opa(bar,LV_OPA_COVER,0);lv_obj_set_style_bg_color(bar,lv_color_white(),0);
    ui_button(bar,"Local",2,2,80,25,select_provider,"local");ui_button(bar,"Spotify",84,2,82,25,select_provider,"soloist");
    ui_button(bar,"YouTube",168,2,80,25,select_provider,"youtube");
    ui_output("Choose playback provider. Actions below apply to the active provider.");
    if(!strcmp(provider,"local"))ui_button(ui_body(),"Save audio",4,70,120,25,download,NULL);
    else if(!strcmp(provider,"youtube")){
        ui_button(ui_body(),"Open",4,70,75,25,remote_command,"start");ui_button(ui_body(),"Volume",81,70,82,25,volume_prompt,NULL);ui_button(ui_body(),"Status",165,70,81,25,remote_command,"status");
    }else{
        ui_button(ui_body(),"Queue",4,70,70,25,remote_command,"queue");ui_button(ui_body(),"Volume",76,70,70,25,volume_prompt,NULL);
        ui_button(ui_body(),"Status",148,70,98,25,remote_command,"status");
    }
}
