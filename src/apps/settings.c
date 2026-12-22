#include "ui.h"
#include "apps.h"
#include "network_settings.h"
typedef enum {SET_HOME,SET_WIFI,SET_BT,SET_STYLE,SET_STATUS} settings_page;
static settings_page page=SET_HOME;
static void show(lv_event_t *e){page=(settings_page)(intptr_t)lv_event_get_user_data(e);ui_open(APP_SETTINGS);}
static void theme(lv_event_t *e){const char *t=lv_event_get_user_data(e);ui_set_theme(t);ui_request("set","theme",t,NULL);}
static void diagnostics(lv_event_t *e){(void)e;ui_request("setup-status",NULL,NULL,NULL);}
void settings_open(void){
    if(page==SET_WIFI||page==SET_BT){network_settings_open(page==SET_BT);return;}
    if(page==SET_HOME){
        ui_button(ui_body(),"Wi-Fi",2,1,122,32,show,(void*)(intptr_t)SET_WIFI);
        ui_button(ui_body(),"Bluetooth",126,1,122,32,show,(void*)(intptr_t)SET_BT);
        ui_button(ui_body(),"Appearance",2,35,122,32,show,(void*)(intptr_t)SET_STYLE);
        ui_button(ui_body(),"Diagnostics",126,35,122,32,show,(void*)(intptr_t)SET_STATUS);
        return;
    }
    ui_button(ui_body(),"<",2,2,27,25,show,(void*)(intptr_t)SET_HOME);
    if(page==SET_STATUS){
        ui_button(ui_body(),"Refresh",31,2,217,25,diagnostics,NULL);
        ui_request("setup-status",NULL,NULL,NULL);
    }else{
        ui_button(ui_body(),"Forest",31,2,71,25,theme,"Forest");
        ui_button(ui_body(),"Rain",104,2,70,25,theme,"Rain");
        ui_button(ui_body(),"Moon",176,2,72,25,theme,"Moon");
        ui_output("Choose the display style.");
    }
}
void settings_menu(void){page=SET_HOME;ui_open(APP_SETTINGS);}
void settings_network(bool bluetooth){page=bluetooth?SET_BT:SET_WIFI;ui_open(APP_SETTINGS);}
