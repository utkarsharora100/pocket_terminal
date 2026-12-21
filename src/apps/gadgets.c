#include "ui.h"
#include "apps.h"
#include <stdio.h>
#include <string.h>
static const char *kind="wifi";
static char selected[256];
static char row_text[20][256];
static lv_obj_t *list;
static void connect_password(const char *password){ui_request("connect",kind,selected,password);}
static void choice(lv_event_t *e){
    const char *line=lv_event_get_user_data(e);snprintf(selected,sizeof(selected),"%s",line);
    if(!strcmp(kind,"wifi")){
        /* nmcli terse escaped colons; unescape SSID before first unescaped separator. */
        size_t j=0;for(size_t i=0;line[i]&&j+1<sizeof(selected);i++){if(line[i]=='\\'&&line[i+1])selected[j++]=line[++i];else if(line[i]==':')break;else selected[j++]=line[i];}selected[j]=0;
        ui_prompt("Wi-Fi password","",true,connect_password);
    }else if(!strcmp(kind,"bluetooth")){
        if(sscanf(line,"Device %17s",selected)==1)ui_request("connect",kind,selected,NULL);
        else ui_output(line);
    }else ui_output(line);
}
static void found(bool ok,const char *text){
    ui_status(ok?"OK":"!");
    if(list){lv_obj_delete(list);list=NULL;}
    if(!ok){ui_output(text);return;}
    list=lv_obj_create(ui_body());lv_obj_remove_style_all(list);lv_obj_set_pos(list,2,29);lv_obj_set_size(list,246,72);
    lv_obj_set_style_bg_color(list,lv_color_white(),0);lv_obj_set_style_bg_opa(list,LV_OPA_COVER,0);
    lv_obj_set_scroll_dir(list,LV_DIR_VER);lv_obj_add_flag(list,LV_OBJ_FLAG_SCROLLABLE);
    const char *p=text;int i=0;
    while(*p&&i<20){size_t n=strcspn(p,"\n");if(n>255)n=255;memcpy(row_text[i],p,n);row_text[i][n]=0;
        ui_button(list,row_text[i],1,i*24,242,23,choice,row_text[i]);p+=strcspn(p,"\n");if(*p)p++;i++;}
}
static void scan(lv_event_t *e){
    kind=lv_event_get_user_data(e);if(list){lv_obj_delete(list);list=NULL;}
    if(!strcmp(kind,"bluetooth"))ui_request_cb(found,"scan",NULL,NULL,NULL);
    else ui_request_cb(found,"devices",kind,NULL,NULL);
}
void gadgets_open(void){
    list=NULL;static const char *k[]={"wifi","bluetooth","usb","i2c","spi"};
    static const char *labels[]={"WiFi","BT","USB","I2C","SPI"};
    for(int i=0;i<5;i++)ui_button(ui_body(),labels[i],i*50+1,2,48,25,scan,(void*)k[i]);
    ui_output("Select a bus to discover devices. Select a result to connect or inspect.");
}
void gadgets_menu(void){if(list){lv_obj_delete(list);list=NULL;}ui_request_cb(found,"devices",kind,NULL,NULL);}
