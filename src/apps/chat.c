#include "ui.h"
#include "apps.h"
static void send(const char *text){ui_request("chat",text,NULL,NULL);}
static void compose(lv_event_t *e){(void)e;ui_prompt("Ask LM Studio","",false,send);}
static void settings(lv_event_t *e){(void)e;ui_open(APP_SETTINGS);}
void chat_open(void){
    ui_button(ui_body(),"New message",2,2,147,25,compose,NULL);
    ui_button(ui_body(),"Connection",152,2,96,25,settings,NULL);
    ui_output("Chat with the model on your PC. Configure its LAN endpoint in Settings.");
}
void chat_menu(void){ui_prompt("Ask LM Studio","",false,send);}
