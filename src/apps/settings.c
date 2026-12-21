#include "ui.h"
#include "apps.h"
#include <stdio.h>
static void endpoint(const char *t){ui_request("set","endpoint",t,NULL);}
static void model(const char *t){ui_request("set","model",t,NULL);}
static void ep(lv_event_t *e){(void)e;ui_prompt("LM Studio URL","http://",false,endpoint);}
static void mo(lv_event_t *e){(void)e;ui_prompt("Model ID (blank = auto)","",false,model);}
static void theme(lv_event_t *e){const char *t=lv_event_get_user_data(e);ui_set_theme(t);ui_request("set","theme",t,NULL);}
static void ocr(lv_event_t *e){ui_request("set","ocr",lv_event_get_user_data(e),NULL);}
static void back(lv_event_t *e){(void)e;ui_open(APP_SETTINGS);}
static void more(lv_event_t *e){(void)e;ui_open(APP_SETTINGS);lv_obj_t *bar=lv_obj_create(ui_body());lv_obj_remove_style_all(bar);lv_obj_set_pos(bar,0,0);lv_obj_set_size(bar,250,28);lv_obj_set_style_bg_color(bar,lv_color_white(),0);lv_obj_set_style_bg_opa(bar,LV_OPA_COVER,0);
    ui_button(bar,"Local OCR",2,2,90,25,ocr,"local");ui_button(bar,"Online OCR",94,2,95,25,ocr,"online");ui_button(bar,"Back",191,2,57,25,back,NULL);
    ui_output("Local: Tesseract. Online: LM Studio vision model. Choose explicitly before sending ink.");
}
void settings_open(void){
    ui_button(ui_body(),"LM URL",2,2,74,25,ep,NULL);ui_button(ui_body(),"Model",78,2,66,25,mo,NULL);
    ui_button(ui_body(),"OCR",146,2,49,25,more,NULL);ui_button(ui_body(),"More",197,2,51,25,more,NULL);
    ui_output("Themes: choose Forest, Rain or Moon.");
    ui_button(ui_body(),"Forest",7,49,72,30,theme,"Forest");
    ui_button(ui_body(),"Rain",89,49,72,30,theme,"Rain");
    ui_button(ui_body(),"Moon",171,49,72,30,theme,"Moon");
}
void settings_menu(void){more(NULL);}
