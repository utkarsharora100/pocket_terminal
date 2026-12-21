#include "ui.h"
#include "apps.h"
#include "process.h"
#include "assets.h"
#include <stdio.h>
#include <string.h>
static char current_track[2048];
static void play(const char *path){
    if(player_play(path)){snprintf(current_track,sizeof(current_track),"%s",path);ui_status(">");ui_output("Player started. Audio output is handled by ffplay.");}
    else {ui_status("!");ui_output("Cannot start ffplay. Install ffmpeg and enter an audio file or authorized stream URL.");}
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
static void spotify_play(const char *uri){ui_request("spotify","play",uri,NULL);}
static void spotify(lv_event_t *e){(void)e;ui_prompt("Spotify track URI","spotify:track:",false,spotify_play);}
static void spotify_pause(lv_event_t *e){(void)e;ui_request("spotify","pause",NULL,NULL);}
static void spotify_devices(lv_event_t *e){(void)e;ui_request("spotify","devices",NULL,NULL);}
void music_open(void){
    track_list=NULL;
    ui_button(ui_body(),"Play",2,2,61,25,enter,NULL);ui_button(ui_body(),"Pause",65,2,61,25,pause,NULL);
    ui_button(ui_body(),"Stop",128,2,60,25,stop,NULL);ui_button(ui_body(),"Files",190,2,58,25,library,NULL);
    const lv_image_dsc_t *art=!strcmp(ui_theme(),"Rain")?&moss_rain:!strcmp(ui_theme(),"Moon")?&moss_moon:&moss_forest;
    ui_output_image("Local music and authorized streams. App actions: Spotify / save.",art);
}
void music_menu(void){
    /* Open a separate view using normal navigation to avoid stale output pointers. */
    ui_open(APP_MUSIC);
    lv_obj_t *bar=lv_obj_create(ui_body());lv_obj_remove_style_all(bar);lv_obj_set_pos(bar,0,0);lv_obj_set_size(bar,250,28);
    lv_obj_set_style_bg_opa(bar,LV_OPA_COVER,0);lv_obj_set_style_bg_color(bar,lv_color_white(),0);
    ui_button(bar,"Spotify",2,2,75,25,spotify,NULL);ui_button(bar,"Pause",79,2,56,25,spotify_pause,NULL);
    ui_button(bar,"Devices",137,2,66,25,spotify_devices,NULL);ui_button(bar,"Save",205,2,43,25,download,NULL);
    ui_output("Spotify Connect requires a Premium account, active device and token. YouTube playback requires an official web player.");
}
