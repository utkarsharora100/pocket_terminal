#include "ui.h"
#include "apps.h"
#include "network_settings.h"
#include <stdio.h>
#include <string.h>
#include <unistd.h>
typedef enum {SET_HOME,SET_AI,SET_BROWSER,SET_SPOTIFY,SET_YOUTUBE,SET_STYLE,SET_STATUS,SET_WIFI,SET_BT,SET_PC,SET_FIRST} settings_page;
static settings_page page=SET_HOME;
static void show(lv_event_t *e){page=(settings_page)(intptr_t)lv_event_get_user_data(e);ui_open(APP_SETTINGS);}
static void endpoint(const char *t){ui_request("set","endpoint",t,NULL);}
static void model(const char *t){ui_request("set","model",t,NULL);}
static void ep(lv_event_t *e){(void)e;ui_prompt("LM Studio URL","http://",false,endpoint);}
static void mo(lv_event_t *e){(void)e;ui_prompt("Model ID (blank = auto)","",false,model);}
static void ai_check(lv_event_t *e){(void)e;ui_request("lm-check",NULL,NULL,NULL);}
static char discovered[12][64];
static void use_server(lv_event_t *e){const char *url=lv_event_get_user_data(e);ui_open(APP_SETTINGS);endpoint(url);}
static void found_servers(bool ok,const char *text){
    ui_status(ok?"OK":"!");
    if(!ok||strncmp(text,"http://",7)){ui_output(text);return;}
    ui_output_clear();
    lv_obj_t *list=lv_obj_create(ui_body());lv_obj_remove_style_all(list);lv_obj_set_pos(list,2,29);lv_obj_set_size(list,246,72);
    lv_obj_add_flag(list,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_scroll_dir(list,LV_DIR_VER);
    for(int i=0;*text&&i<12;i++){
        size_t n=strcspn(text,"\n");
        if(n>=sizeof(discovered[0]))break;
        memcpy(discovered[i],text,n);discovered[i][n]=0;
        if(n)ui_button(list,discovered[i],1,i*26,242,25,use_server,discovered[i]);
        text+=n;if(*text)text++;
    }
}
static void discover_pc(lv_event_t *e){(void)e;ui_open(APP_SETTINGS);ui_request_cb(found_servers,"lm-discover",NULL,NULL,NULL);}

static void theme(lv_event_t *e){const char *t=lv_event_get_user_data(e);ui_set_theme(t);ui_request("set","theme",t,NULL);}
static void ocr(lv_event_t *e){ui_request("set","ocr",lv_event_get_user_data(e),NULL);}
static void browser_setup(lv_event_t *e){ui_request("browser-setup",lv_event_get_user_data(e),NULL,NULL);}
static void engine(lv_event_t *e){ui_request("browser-setup","engine",lv_event_get_user_data(e),NULL);}
static void web_account(lv_event_t *e){browser_open_url(lv_event_get_user_data(e));}
static void pc_setup(lv_event_t *e){ui_request("setup-web",lv_event_get_user_data(e),NULL,NULL);}
static void diagnostics(lv_event_t *e){(void)e;ui_request("setup-status",NULL,NULL,NULL);}
static void home_button(void){ui_button(ui_body(),"<",2,2,27,25,show,(void*)(intptr_t)SET_HOME);}
static lv_obj_t *setup_row(const char *text,int col,int y,lv_event_cb_t cb,void *data){return ui_button(ui_body(),text,col?126:2,y,122,24,cb,data);}
void settings_open(void){
    if(page==SET_FIRST&&!settings_first_run_pending())page=SET_HOME;
    if(page==SET_FIRST){
        ui_button(ui_body(),"Retry",2,2,79,25,pc_setup,"restart");
        ui_button(ui_body(),"Wi-Fi",84,2,79,25,show,(void*)(intptr_t)SET_WIFI);
        ui_button(ui_body(),"Skip",166,2,82,25,pc_setup,"skip");
        ui_output("Open the setup website on a computer on the same network. Tap Retry to get its address and pairing code.");
        return;
    }
    if(page==SET_HOME){
        setup_row("Wi-Fi",0,1,show,(void*)(intptr_t)SET_WIFI);setup_row("Bluetooth",1,1,show,(void*)(intptr_t)SET_BT);
        setup_row("AI connection",0,26,show,(void*)(intptr_t)SET_AI);setup_row("Browser",1,26,show,(void*)(intptr_t)SET_BROWSER);
        setup_row("Spotify",0,51,show,(void*)(intptr_t)SET_SPOTIFY);setup_row("YouTube",1,51,show,(void*)(intptr_t)SET_YOUTUBE);
        setup_row("Appearance",0,76,show,(void*)(intptr_t)SET_STYLE);setup_row("PC setup",1,76,show,(void*)(intptr_t)SET_PC);
        return;
    }
    if(page==SET_WIFI||page==SET_BT){network_settings_open(page==SET_BT);return;}
    /* A dedicated back control remains available when an asynchronous result replaces the lower pane. */
    if(page==SET_AI){
        home_button();ui_button(ui_body(),"LM URL",31,2,71,25,ep,NULL);ui_button(ui_body(),"Model",104,2,70,25,mo,NULL);ui_button(ui_body(),"Check",176,2,72,25,ai_check,NULL);
        ui_output("Enable LAN access in LM Studio. Find PC looks for port 1234 on your local network.");
        ui_button(ui_body(),"Find PC",4,70,242,25,discover_pc,NULL);
    }else if(page==SET_BROWSER){
        home_button();ui_button(ui_body(),"Start",31,2,79,25,browser_setup,"start");ui_button(ui_body(),"Status",112,2,73,25,browser_setup,"status");ui_button(ui_body(),"Auto",187,2,61,25,engine,"auto");
        ui_output("The local browser starts automatically when you open a website.");
        ui_button(ui_body(),"WPE",4,70,116,25,engine,"wpe");ui_button(ui_body(),"Chromium",124,70,122,25,engine,"chromium");
    }else if(page==SET_SPOTIFY){
        home_button();ui_button(ui_body(),"Sign in",31,2,108,25,web_account,"https://accounts.spotify.com/login");ui_button(ui_body(),"Open",142,2,106,25,web_account,"https://open.spotify.com");
        ui_output("Use your Spotify account on its official website. No developer key.");
    }else if(page==SET_YOUTUBE){
        home_button();ui_button(ui_body(),"Sign in",31,2,108,25,web_account,"https://accounts.google.com/ServiceLogin?continue=https%3A%2F%2Fmusic.youtube.com%2F");ui_button(ui_body(),"Open",142,2,106,25,web_account,"https://music.youtube.com");
        ui_output("Use your Google account on the official YouTube Music site.");
    }else if(page==SET_PC){
        home_button();ui_button(ui_body(),"Start",31,2,53,25,pc_setup,"start");ui_button(ui_body(),"Status",86,2,53,25,pc_setup,"status");ui_button(ui_body(),"Stop",141,2,51,25,pc_setup,"stop");ui_button(ui_body(),"Check",194,2,54,25,diagnostics,NULL);
        ui_output("Start local setup. Open the shown address on your PC and enter the code. For tokens use encrypted setup from the terminal.");
    }else if(page==SET_STATUS){home_button();ui_label(ui_body(),"Device setup",34,4,210,22);ui_request("setup-status",NULL,NULL,NULL);
    }else{
        home_button();ui_button(ui_body(),"Forest",31,2,71,25,theme,"Forest");ui_button(ui_body(),"Rain",104,2,70,25,theme,"Rain");ui_button(ui_body(),"Moon",176,2,72,25,theme,"Moon");
        ui_output("Choose appearance and handwriting recognition preference.");
        ui_button(ui_body(),"Offline OCR",4,70,116,25,ocr,"local");ui_button(ui_body(),"Online OCR",124,70,122,25,ocr,"online");
    }
}
void settings_menu(void){page=settings_first_run_pending()?SET_FIRST:SET_HOME;ui_open(APP_SETTINGS);}

void settings_network(bool bluetooth){page=bluetooth?SET_BT:SET_WIFI;ui_open(APP_SETTINGS);}

bool settings_first_run_pending(void){return access(service_path("setup-onboarding.json"),F_OK)!=0;}
bool settings_first_run_visible(void){return ui_current()==APP_SETTINGS&&page==SET_FIRST;}
void settings_first_run(void){page=SET_FIRST;ui_open(APP_SETTINGS);}
