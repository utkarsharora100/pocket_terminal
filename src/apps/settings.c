#include "ui.h"
#include "apps.h"
#include "network_settings.h"
#include <stdio.h>
#include <string.h>
typedef enum {SET_HOME,SET_AI,SET_BROWSER,SET_SPOTIFY,SET_YOUTUBE,SET_STYLE,SET_STATUS,SET_WIFI,SET_BT} settings_page;
static settings_page page=SET_HOME;
static void show(lv_event_t *e){page=(settings_page)(intptr_t)lv_event_get_user_data(e);ui_open(APP_SETTINGS);}
static void endpoint(const char *t){ui_request("set","endpoint",t,NULL);}
static void model(const char *t){ui_request("set","model",t,NULL);}
static void ep(lv_event_t *e){(void)e;ui_prompt("LM Studio URL","http://",false,endpoint);}
static void mo(lv_event_t *e){(void)e;ui_prompt("Model ID (blank = auto)","",false,model);}
static void ai_check(lv_event_t *e){(void)e;ui_request("lm-check",NULL,NULL,NULL);}
static void theme(lv_event_t *e){const char *t=lv_event_get_user_data(e);ui_set_theme(t);ui_request("set","theme",t,NULL);}
static void ocr(lv_event_t *e){ui_request("set","ocr",lv_event_get_user_data(e),NULL);}
static void browser_setup(lv_event_t *e){ui_request("browser-setup",lv_event_get_user_data(e),NULL,NULL);}
static void engine(lv_event_t *e){ui_request("browser-setup","engine",lv_event_get_user_data(e),NULL);}
static void soloist_key(const char *value){ui_request("soloist-setup","key",value,NULL);}
static void key(lv_event_t *e){(void)e;ui_prompt("Spotify Soloist API key","",true,soloist_key);}
static void spotify_setup(lv_event_t *e){ui_request("soloist-setup",lv_event_get_user_data(e),NULL,NULL);}
static void youtube_key_saved(const char *value){ui_request("music-catalog","key","youtube",value);}
static void youtube_key(lv_event_t *e){(void)e;ui_prompt("YouTube Data API key","",true,youtube_key_saved);}
static void youtube_setup(lv_event_t *e){ui_request("youtube",lv_event_get_user_data(e),NULL,NULL);}
static void home_button(void){ui_button(ui_body(),"<",2,2,27,25,show,(void*)(intptr_t)SET_HOME);}
static lv_obj_t *setup_row(const char *text,int col,int y,lv_event_cb_t cb,void *data){return ui_button(ui_body(),text,col?126:2,y,122,24,cb,data);}
void settings_open(void){
    if(page==SET_HOME){
        setup_row("Wi-Fi",0,1,show,(void*)(intptr_t)SET_WIFI);setup_row("Bluetooth",1,1,show,(void*)(intptr_t)SET_BT);
        setup_row("AI connection",0,26,show,(void*)(intptr_t)SET_AI);setup_row("Browser",1,26,show,(void*)(intptr_t)SET_BROWSER);
        setup_row("Spotify",0,51,show,(void*)(intptr_t)SET_SPOTIFY);setup_row("YouTube",1,51,show,(void*)(intptr_t)SET_YOUTUBE);
        setup_row("Appearance",0,76,show,(void*)(intptr_t)SET_STYLE);setup_row("Diagnostics",1,76,show,(void*)(intptr_t)SET_STATUS);
        return;
    }
    if(page==SET_WIFI||page==SET_BT){network_settings_open(page==SET_BT);return;}
    /* A dedicated back control remains available when an asynchronous result replaces the lower pane. */
    if(page==SET_AI){
        home_button();ui_button(ui_body(),"LM URL",31,2,71,25,ep,NULL);ui_button(ui_body(),"Model",104,2,70,25,mo,NULL);ui_button(ui_body(),"Check",176,2,72,25,ai_check,NULL);
        ui_output("LM Studio is the only service intended to run on your PC. Set its LAN URL and model.");
    }else if(page==SET_BROWSER){
        home_button();ui_button(ui_body(),"Start",31,2,79,25,browser_setup,"start");ui_button(ui_body(),"Status",112,2,73,25,browser_setup,"status");ui_button(ui_body(),"Auto",187,2,61,25,engine,"auto");
        ui_output("The local browser starts automatically when you open a website.");
        ui_button(ui_body(),"WPE",4,70,116,25,engine,"wpe");ui_button(ui_body(),"Chromium",124,70,122,25,engine,"chromium");
    }else if(page==SET_SPOTIFY){
        home_button();ui_button(ui_body(),"API Key",31,2,83,25,key,NULL);ui_button(ui_body(),"Start",116,2,65,25,spotify_setup,"start");ui_button(ui_body(),"Status",183,2,65,25,spotify_setup,"status");
        ui_output("Install the official Soloist binary, get your personal API key, then Start. Pair on your phone once.");
    }else if(page==SET_YOUTUBE){
        home_button();ui_button(ui_body(),"API Key",31,2,72,25,youtube_key,NULL);ui_button(ui_body(),"Open",105,2,71,25,youtube_setup,"start");ui_button(ui_body(),"Status",178,2,70,25,youtube_setup,"status");
        ui_output("API key enables song search. Playback requires a visible YouTube player on a local display at least 200x200.");
    }else if(page==SET_STATUS){home_button();ui_label(ui_body(),"Device setup",34,4,210,22);ui_request("setup-status",NULL,NULL,NULL);
    }else{
        home_button();ui_button(ui_body(),"Forest",31,2,71,25,theme,"Forest");ui_button(ui_body(),"Rain",104,2,70,25,theme,"Rain");ui_button(ui_body(),"Moon",176,2,72,25,theme,"Moon");
        ui_output("Choose appearance and handwriting recognition preference.");
        ui_button(ui_body(),"Offline OCR",4,70,116,25,ocr,"local");ui_button(ui_body(),"Online OCR",124,70,122,25,ocr,"online");
    }
}
void settings_menu(void){page=SET_HOME;ui_open(APP_SETTINGS);}

void settings_network(bool bluetooth){page=bluetooth?SET_BT:SET_WIFI;ui_open(APP_SETTINGS);}
