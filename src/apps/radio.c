#include "ui.h"
#include "apps.h"
static void run(lv_event_t *e){ui_request("radio",lv_event_get_user_data(e),NULL,NULL);}
void radio_open(void){
    ui_button(ui_body(),"Interfaces",2,2,81,25,run,"interfaces");
    ui_button(ui_body(),"Modes",85,2,79,25,run,"capabilities");
    ui_button(ui_body(),"Driver",166,2,82,25,run,"driver");
    ui_output("Inspect wireless interfaces, supported modes and the installed firmware. No radio settings are changed.");
}
void radio_menu(void){ui_request("radio","interfaces",NULL,NULL);}
