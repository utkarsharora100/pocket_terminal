#include "ui.h"
#include "apps.h"
#include <stdio.h>
static uint8_t pixels[104*64*2];
static lv_image_dsc_t image={.header={.magic=LV_IMAGE_HEADER_MAGIC,.cf=LV_COLOR_FORMAT_RGB565,.w=104,.h=64,.stride=208},.data_size=sizeof(pixels),.data=pixels};
static char last[2048];
static void loaded(bool success,const char *text){
    ui_status(success?"OK":"!");
    FILE *f=success?fopen(service_path("reader.rgb"),"rb"):NULL;
    if(f){size_t n=fread(pixels,1,sizeof(pixels),f);fclose(f);if(n==sizeof(pixels)){lv_image_cache_drop(&image);ui_output_image(text,&image);return;}}
    ui_output(text);
}
static void browse(const char *url){snprintf(last,sizeof(last),"%s",url);ui_request_cb(loaded,"browse",url,NULL,NULL);}
static void enter(lv_event_t *e){(void)e;ui_prompt("Web address",last,false,browse);}
static void reload(lv_event_t *e){(void)e;if(*last)ui_request_cb(loaded,"browse",last,NULL,NULL);}
void browser_open(void){
    ui_button(ui_body(),"Address",2,2,155,25,enter,NULL);ui_button(ui_body(),"Reload",160,2,88,25,reload,NULL);
    ui_output("Text and image reader. Enter an HTTP or HTTPS address.");
}
void browser_menu(void){ui_prompt("Web address",last,false,browse);}
