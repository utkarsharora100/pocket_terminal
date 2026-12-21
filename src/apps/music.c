#include "ui.h"
#include "apps.h"
#include "process.h"
#include "assets.h"
#include <stdio.h>
#include <string.h>

#define MAX_TRACKS 20
static char current_track[2048];
static const char *provider="local";
static char local_tracks[MAX_TRACKS][512];
typedef struct {char id[128],title[241],artist[241];} catalog_track;
static catalog_track results[MAX_TRACKS];
static lv_obj_t *track_list;
static bool showing_saved;

static void play(const char *path){
    if(player_play(path)){
        snprintf(current_track,sizeof(current_track),"%s",path);
        ui_status(">");ui_output("Playing audio.");
    }else{ui_status("!");ui_output("Could not start audio. Check mpv and the audio file.");}
}
static void enter(lv_event_t *e){(void)e;ui_prompt("Audio file or URL",current_track,false,play);}
static void pause(lv_event_t *e){(void)e;if(player_pause())ui_status("II");else ui_output("No audio playing.");}
static void stop(lv_event_t *e){(void)e;player_stop();ui_status("");ui_output("Playback stopped.");}

static void clear_list(void){
    if(track_list){lv_obj_delete(track_list);track_list=NULL;}
}
static lv_obj_t *new_list(void){
    clear_list();ui_output_clear();
    track_list=lv_obj_create(ui_body());lv_obj_remove_style_all(track_list);
    lv_obj_set_pos(track_list,2,29);lv_obj_set_size(track_list,246,72);
    lv_obj_set_style_bg_color(track_list,lv_color_white(),0);
    lv_obj_set_style_bg_opa(track_list,LV_OPA_COVER,0);
    lv_obj_add_flag(track_list,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_scroll_dir(track_list,LV_DIR_VER);
    lv_obj_set_scrollbar_mode(track_list,LV_SCROLLBAR_MODE_AUTO);
    return track_list;
}
static void track_click(lv_event_t *e){play(lv_event_get_user_data(e));}
static void library_result(bool ok,const char *text){
    if(!ok){ui_status("!");ui_output(text);return;}
    lv_obj_t *list=new_list();
    const char *p=text;
    for(int i=0;*p&&i<MAX_TRACKS;i++){
        size_t n=strcspn(p,"\n");if(n>511)n=511;
        memcpy(local_tracks[i],p,n);local_tracks[i][n]=0;
        if(local_tracks[i][0]=='/'){
            const char *name=strrchr(local_tracks[i],'/');
            ui_button(list,name?name+1:local_tracks[i],1,i*25,242,24,track_click,local_tracks[i]);
        }else ui_label(list,local_tracks[i],2,i*23,240,23);
        p+=strcspn(p,"\n");if(*p)p++;
    }
    ui_status("OK");
}
static void library(lv_event_t *e){(void)e;clear_list();ui_request_cb(library_result,"music-library",NULL,NULL,NULL);}
static void download_url(const char *url){ui_request("music-download",url,NULL,NULL);}
static void download(lv_event_t *e){(void)e;ui_open(APP_MUSIC);ui_prompt("Audio download URL","https://",false,download_url);}

static void remote_result(bool ok,const char *text){
    ui_status(ok?"OK":"!");
    if(ok&&track_list)ui_output_clear();else ui_output(text);
}
static void remote_play(const char *uri){
    player_stop();ui_request_cb(remote_result,provider,"play",uri,NULL);
}
static void remote_enter(lv_event_t *e){
    (void)e;ui_open(APP_MUSIC);
    ui_prompt(!strcmp(provider,"youtube")?"Video ID or URL":"Spotify URI","",false,remote_play);
}
static void remote_command(lv_event_t *e){ui_request_cb(remote_result,provider,lv_event_get_user_data(e),NULL,NULL);}
static void menu_command(lv_event_t *e){ui_open(APP_MUSIC);remote_command(e);}
static void select_provider(lv_event_t *e){provider=lv_event_get_user_data(e);ui_open(APP_MUSIC);}
static void volume(const char *value){ui_request(provider,"volume",value,NULL);}
static void volume_prompt(lv_event_t *e){(void)e;ui_open(APP_MUSIC);ui_prompt("Volume 0-100","50",false,volume);}
static void result_play(lv_event_t *e){
    const catalog_track *item=lv_event_get_user_data(e);
    remote_play(item->id);
}
static void catalog_result(bool ok,const char *text);
static void removed(bool ok,const char *text){
    if(!ok){ui_status("!");ui_output(text);return;}
    ui_request_cb(catalog_result,"music-catalog","saved",provider,NULL);
}
static void result_save(lv_event_t *e){
    if(service_busy()){ui_status("Wait");return;}
    const catalog_track *item=lv_event_get_user_data(e);
    if(showing_saved){ui_request_cb(removed,"music-catalog","remove",provider,item->id);return;}
    char row[620];snprintf(row,sizeof(row),"%s\t%s\t%s",item->id,item->title,item->artist);
    ui_request_cb(remote_result,"music-catalog","save",provider,row);
}
static bool parse_track(const char *line,size_t n,catalog_track *item){
    const char *a=memchr(line,'\t',n);
    if(!a)return false;
    const char *b=memchr(a+1,'\t',n-(size_t)(a+1-line));
    if(!b)return false;
    size_t id=a-line,title=b-a-1,artist=n-(size_t)(b+1-line);
    if(!id||id>=sizeof(item->id)||title>=sizeof(item->title)||artist>=sizeof(item->artist))return false;
    memcpy(item->id,line,id);item->id[id]=0;
    memcpy(item->title,a+1,title);item->title[title]=0;
    memcpy(item->artist,b+1,artist);item->artist[artist]=0;
    return true;
}
static void catalog_result(bool ok,const char *text){
    if(!ok){ui_status("!");ui_output(text);return;}
    lv_obj_t *list=new_list();
    const char *p=text;int i=0;
    while(*p&&i<MAX_TRACKS){
        size_t n=strcspn(p,"\n");
        if(parse_track(p,n,&results[i])){
            int y=i*36;
            ui_label(list,results[i].title,2,y,142,17);
            lv_obj_t *artist=ui_label(list,results[i].artist,2,y+17,142,17);
            lv_obj_set_style_text_font(artist,&lv_font_montserrat_12,0);
            ui_button(list,"Play",146,y+3,45,29,result_play,&results[i]);
            ui_button(list,showing_saved?"Remove":"Save",193,y+3,48,29,result_save,&results[i]);
            i++;
        }
        p+=n;if(*p)p++;
    }
    if(!i){clear_list();ui_output(text);}
    ui_status("OK");
}
static void search_text(const char *query){
    if(service_busy()){ui_status("Wait");return;}
    showing_saved=false;clear_list();ui_request_cb(catalog_result,"music-catalog","search",provider,query);
}
static void search(lv_event_t *e){(void)e;ui_prompt("Song or artist","",false,search_text);}
static void saved(lv_event_t *e){
    (void)e;if(service_busy()){ui_status("Wait");return;}
    showing_saved=true;clear_list();ui_request_cb(catalog_result,"music-catalog","saved",provider,NULL);
}

void music_open(void){
    track_list=NULL;showing_saved=false;
    if(strcmp(provider,"local")){
        ui_button(ui_body(),"Search",2,2,61,25,search,NULL);
        ui_button(ui_body(),"Saved",65,2,61,25,saved,NULL);
        ui_button(ui_body(),"Pause",128,2,60,25,remote_command,"pause");
        ui_button(ui_body(),"Next",190,2,58,25,remote_command,"next");
        ui_output(!strcmp(provider,"youtube")?"Find music videos. Play using the visible YouTube player. Save adds to your list.":"Find songs and artists on Spotify. Play on your paired Pi. Save adds to your list.");
        return;
    }
    ui_button(ui_body(),"Play",2,2,61,25,enter,NULL);ui_button(ui_body(),"Pause",65,2,61,25,pause,NULL);
    ui_button(ui_body(),"Stop",128,2,60,25,stop,NULL);ui_button(ui_body(),"Files",190,2,58,25,library,NULL);
    const lv_image_dsc_t *art=!strcmp(ui_theme(),"Rain")?&moss_rain:!strcmp(ui_theme(),"Moon")?&moss_moon:&moss_forest;
    ui_output_image("Choose a local song.",art);
}
static void open_music_web(lv_event_t *e){
    (void)e;browser_open_url(!strcmp(provider,"youtube")?"https://music.youtube.com":"https://open.spotify.com");
}
void music_menu(void){
    ui_open(APP_MUSIC);ui_output_clear();
    lv_obj_t *bar=lv_obj_create(ui_body());lv_obj_remove_style_all(bar);lv_obj_set_pos(bar,0,0);lv_obj_set_size(bar,250,28);
    lv_obj_set_style_bg_opa(bar,LV_OPA_COVER,0);lv_obj_set_style_bg_color(bar,lv_color_white(),0);lv_obj_remove_flag(bar,LV_OBJ_FLAG_SCROLLABLE);
    ui_button(bar,"Local",2,2,80,25,select_provider,"local");ui_button(bar,"Spotify",84,2,82,25,select_provider,"soloist");
    ui_button(bar,"YouTube",168,2,80,25,select_provider,"youtube");
    if(!strcmp(provider,"local")){
        ui_label(ui_body(),"Play files or download permitted audio.",4,32,242,34);
        ui_button(ui_body(),"Download",4,70,120,25,download,NULL);
    }else{
        ui_label(ui_body(),!strcmp(provider,"youtube")?"Visible player or website":"Pair Pi or open website",4,32,160,30);
        ui_button(ui_body(),"Web",168,33,78,29,open_music_web,NULL);
        ui_button(ui_body(),!strcmp(provider,"youtube")?"Open":"Now",4,70,75,25,menu_command,!strcmp(provider,"youtube")?"start":"now");
        ui_button(ui_body(),"Volume",81,70,82,25,volume_prompt,NULL);
        ui_button(ui_body(),"Play URL",165,70,81,25,remote_enter,NULL);
    }
}
