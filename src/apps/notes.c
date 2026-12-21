#include "ui.h"
#include "apps.h"
#include "ink_pad.h"
static ink_pad pad;
static void clear(lv_event_t *e){(void)e;ink_pad_clear(&pad);}
static void save(const char *text){ui_request("note-save",text,NULL,NULL);}
static void recognized(bool ok,const char *text){ui_status(ok?"OK":"!");if(ok)ui_prompt("Review & save",text,false,save);else ui_output(text);}
static void recognize(lv_event_t *e){
    if(!ink_pad_write_pgm(&pad,service_path("ink.pgm"))){ui_status("!");return;}
    ui_request_cb(recognized,"recognize",lv_event_get_user_data(e),NULL,NULL);
}
static void typed(lv_event_t *e){(void)e;ui_prompt("Write a note","",false,save);}
static void new_note(lv_event_t *e){(void)e;ui_open(APP_NOTES);}
void notes_open(void){
    ui_button(ui_body(),"Clear",2,2,53,25,clear,NULL);ui_button(ui_body(),"Local",57,2,61,25,recognize,"local");
    ui_button(ui_body(),"Online",120,2,66,25,recognize,"online");ui_button(ui_body(),"Type",188,2,60,25,typed,NULL);
    ink_pad_open(&pad,ui_body(),4,30);

}
void notes_menu(void){
    ui_open(APP_NOTES);ui_button(ui_body(),"New ink",2,2,85,25,new_note,NULL);ui_request("notes",NULL,NULL,NULL);
}
