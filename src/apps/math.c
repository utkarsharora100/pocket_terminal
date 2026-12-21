#include "ui.h"
#include "apps.h"
#include "ink_pad.h"
#include <stdio.h>
#include <string.h>

static ink_pad pad;
static char expression[512];

static void undo(lv_event_t *event){(void)event;if(!service_busy())ink_pad_undo(&pad);}
static void submit(const char *text){
    if(strlen(text)>500){ui_status("!");ui_output("Expression exceeds 500 characters.");return;}
    snprintf(expression,sizeof(expression),"%s",text);
    lv_obj_add_flag(pad.canvas,LV_OBJ_FLAG_HIDDEN);
    ui_request("math-solve",expression,NULL,NULL);
}
static void edit(lv_event_t *event){(void)event;if(!service_busy())ui_prompt("Review & solve",expression,false,submit);}
static void recognized(bool ok,const char *text){
    ui_status(ok?"OK":"!");
    if(!ok){ui_output(text);return;}
    snprintf(expression,sizeof(expression),"%s",text);
    expression[strcspn(expression,"\r\n")]=0;
    ui_output(expression);
    ui_prompt("Review & solve",expression,false,submit);
}
static void recognize(lv_event_t *event){
    (void)event;if(service_busy())return;
    if(!ink_pad_write_scg(&pad,service_path("math.scgink"))){ui_status("Ink");return;}
    lv_obj_add_flag(pad.canvas,LV_OBJ_FLAG_HIDDEN);
    ui_request_cb(recognized,"math-recognize",NULL,NULL,NULL);
}
static void new_ink(lv_event_t *event){(void)event;if(service_busy())return;ui_output_clear();ink_pad_clear(&pad);lv_obj_remove_flag(pad.canvas,LV_OBJ_FLAG_HIDDEN);expression[0]=0;}
void math_open(void){
    expression[0]=0;
    ui_button(ui_body(),"New",2,2,48,25,new_ink,NULL);
    ui_button(ui_body(),"Undo",52,2,51,25,undo,NULL);
    ui_button(ui_body(),"Read",105,2,65,25,recognize,NULL);
    ui_button(ui_body(),"Edit",172,2,76,25,edit,NULL);
    ink_pad_open(&pad,ui_body(),4,30);
}
static void help(lv_event_t *event){
    (void)event;lv_obj_add_flag(pad.canvas,LV_OBJ_FLAG_HIDDEN);
    ui_output("Draw one expression and tap Read. Review it, then OK to solve. Edit also accepts typed math: 2x+1=5, sqrt(9), diff(x^2,x), integrate(x,x,0,1), limit(sin(x)/x,x,0).");
}
void math_menu(void){
    ui_open(APP_MATH);
    help(NULL);
}
