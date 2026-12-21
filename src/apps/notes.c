#include "ui.h"
#include "apps.h"
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define W 242
#define H 68
static uint16_t ink[W*H];
static lv_obj_t *canvas;
static int px=-1,py=-1;
static void point(int x,int y){for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)if(x+i>=0&&x+i<W&&y+j>=0&&y+j<H)ink[(y+j)*W+x+i]=0;}
static void draw(lv_event_t *e){
    lv_event_code_t code=lv_event_get_code(e);if(code==LV_EVENT_RELEASED||code==LV_EVENT_PRESS_LOST){px=py=-1;return;}
    lv_indev_t *input=lv_indev_active();if(!input)return;
    lv_point_t p;lv_indev_get_point(input,&p);lv_area_t a;lv_obj_get_coords(canvas,&a);int x=p.x-a.x1,y=p.y-a.y1;
    if(x<0||x>=W||y<0||y>=H){px=py=-1;return;}
    int x0=px<0?x:px,y0=py<0?y:py,dx=abs(x-x0),dy=-abs(y-y0),sx=x0<x?1:-1,sy=y0<y?1:-1,err=dx+dy;
    while(1){point(x0,y0);if(x0==x&&y0==y)break;int e2=2*err;if(e2>=dy){err+=dy;x0+=sx;}if(e2<=dx){err+=dx;y0+=sy;}}
    px=x;py=y;lv_obj_invalidate(canvas);
}
static void clear(lv_event_t *e){(void)e;memset(ink,255,sizeof(ink));px=py=-1;lv_obj_invalidate(canvas);}
static bool write_ink(void){
    FILE *f=fopen(service_path("ink.pgm"),"wb");if(!f)return false;
    fprintf(f,"P5\n%d %d\n255\n",W*3,H*3);
    for(int y=0;y<H*3;y++)for(int x=0;x<W*3;x++)fputc(ink[(y/3)*W+x/3]?255:0,f);
    return fclose(f)==0;
}
static void save(const char *text){ui_request("note-save",text,NULL,NULL);}
static void recognized(bool ok,const char *text){ui_status(ok?"OK":"!");if(ok)ui_prompt("Review & save",text,false,save);else ui_output(text);}
static void recognize(lv_event_t *e){
    if(!write_ink()){ui_status("!");return;}
    ui_request_cb(recognized,"recognize",lv_event_get_user_data(e),NULL,NULL);
}
static void typed(lv_event_t *e){(void)e;ui_prompt("Write a note","",false,save);}
static void new_note(lv_event_t *e){(void)e;ui_open(APP_NOTES);}
void notes_open(void){
    memset(ink,255,sizeof(ink));px=py=-1;
    ui_button(ui_body(),"Clear",2,2,53,25,clear,NULL);ui_button(ui_body(),"Local",57,2,61,25,recognize,"local");
    ui_button(ui_body(),"Online",120,2,66,25,recognize,"online");ui_button(ui_body(),"Type",188,2,60,25,typed,NULL);
    canvas=lv_canvas_create(ui_body());lv_canvas_set_buffer(canvas,ink,W,H,LV_COLOR_FORMAT_RGB565);lv_obj_set_pos(canvas,4,30);
    lv_obj_set_style_border_width(canvas,1,0);lv_obj_add_flag(canvas,LV_OBJ_FLAG_CLICKABLE);lv_obj_remove_flag(canvas,LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_add_event_cb(canvas,draw,LV_EVENT_PRESSING,NULL);lv_obj_add_event_cb(canvas,draw,LV_EVENT_RELEASED,NULL);lv_obj_add_event_cb(canvas,draw,LV_EVENT_PRESS_LOST,NULL);
}
void notes_menu(void){
    ui_open(APP_NOTES);ui_button(ui_body(),"New ink",2,2,85,25,new_note,NULL);ui_request("notes",NULL,NULL,NULL);
}
