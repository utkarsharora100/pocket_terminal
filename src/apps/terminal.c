#include "ui.h"
#include "apps.h"
#include "process.h"
static void command(const char *text){terminal_send(text);terminal_send("\n");}
static void enter(lv_event_t *e){(void)e;ui_prompt("Shell command","",false,command);}
static void interrupt(lv_event_t *e){(void)e;terminal_send("\003");}
static void reset(lv_event_t *e){(void)e;terminal_close();terminal_open();ui_output(terminal_text());}
void terminal_app_open(void){
    ui_button(ui_body(),"Command",2,2,115,25,enter,NULL);
    ui_button(ui_body(),"Ctrl-C",119,2,65,25,interrupt,NULL);ui_button(ui_body(),"Reset",186,2,62,25,reset,NULL);
    if(terminal_open())ui_output(terminal_text());else ui_output("Could not allocate a terminal.");
}
void terminal_app_menu(void){ui_prompt("Shell command","",false,command);}
