#include "ui.h"
#include "apps.h"
#include "network_settings.h"
#include <stdio.h>
#include <string.h>

#define MAX_ROWS 30
typedef struct {char id[128],name[128],detail[192];} network_row;
static network_row rows[MAX_ROWS],selected;
static bool is_bt,saved_view,hidden_network;
static char hidden_ssid[40],static_ip[64];
static const char *pending_action;
static void main_view(bool query_status);
static void options_view(lv_event_t *e);
static void item_view(void);
static void list_result(bool ok,const char *text);
static const char *service(void){return is_bt?"bluetooth":"wifi";}

static void clean(void){ui_output_clear();lv_obj_clean(ui_body());}
static void settings_back(lv_event_t *e){(void)e;settings_menu();}
static void main_back(lv_event_t *e){(void)e;if(!service_busy())main_view(true);}
static void status_result(bool ok,const char *text){ui_status(ok?"OK":"!");ui_output(text);}
static void request(const char *action,const char *target,const char *value){
    if(service_busy()){ui_status("Wait");return;}
    main_view(false);ui_request_cb(status_result,service(),action,target,value);
}
static void run_action(lv_event_t *e){request(lv_event_get_user_data(e),NULL,NULL);}
static void run_selected(lv_event_t *e){request(lv_event_get_user_data(e),selected.id,NULL);}
static void status_button(lv_event_t *e){(void)e;request("status",NULL,NULL);}
static void grid_button(const char *label,int col,int row,lv_event_cb_t cb,void *data){
    ui_button(ui_body(),label,2+124*col,28+24*row,122,23,cb,data);
}
static void three_button(const char *label,int col,int row,lv_event_cb_t cb,void *data){
    ui_button(ui_body(),label,2+83*col,28+24*row,81,23,cb,data);
}
static void header(const char *title,lv_event_cb_t back){
    ui_button(ui_body(),"<",2,2,27,23,back,NULL);
    ui_label(ui_body(),title,33,2,214,22);
}
static void show_list(bool saved){
    if(service_busy()){ui_status("Wait");return;}
    saved_view=saved;main_view(false);
    ui_request_cb(list_result,service(),saved?(is_bt?"paired":"saved"):"scan",NULL,NULL);
}
static void scan(lv_event_t *e){(void)e;show_list(false);}
static void saved(lv_event_t *e){(void)e;show_list(true);}
static void list_back(lv_event_t *e){(void)e;show_list(saved_view);}
static void main_view(bool query_status){
    clean();
    ui_button(ui_body(),"<",2,2,27,25,settings_back,NULL);
    ui_button(ui_body(),"Scan",31,2,62,25,scan,NULL);
    ui_button(ui_body(),is_bt?"Paired":"Saved",95,2,78,25,saved,NULL);
    ui_button(ui_body(),"More",175,2,73,25,options_view,NULL);
    if(query_status)ui_request_cb(status_result,service(),"status",NULL,NULL);
    else ui_output(is_bt?"Scan for nearby devices or manage paired devices.":"Find Wi-Fi networks or manage saved connections.");
}
static void choose(lv_event_t *e){
    selected=*(network_row*)lv_event_get_user_data(e);
    item_view();
}
static bool parse(const char *p,size_t n,network_row *row){
    const char *a=memchr(p,'\t',n);if(!a)return false;
    const char *b=memchr(a+1,'\t',n-(size_t)(a+1-p));if(!b)return false;
    size_t id=a-p,name=b-a-1,detail=n-(size_t)(b+1-p);
    if(!id||id>=sizeof(row->id)||name>=sizeof(row->name)||detail>=sizeof(row->detail))return false;
    memcpy(row->id,p,id);row->id[id]=0;memcpy(row->name,a+1,name);row->name[name]=0;
    memcpy(row->detail,b+1,detail);row->detail[detail]=0;return true;
}
static void list_result(bool ok,const char *text){
    ui_status(ok?"OK":"!");if(!ok){ui_output(text);return;}
    ui_output_clear();
    lv_obj_t *list=lv_obj_create(ui_body());lv_obj_remove_style_all(list);
    lv_obj_set_pos(list,2,29);lv_obj_set_size(list,246,72);
    lv_obj_set_style_bg_color(list,lv_color_white(),0);lv_obj_set_style_bg_opa(list,LV_OPA_COVER,0);
    lv_obj_add_flag(list,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_scroll_dir(list,LV_DIR_VER);
    int i=0;const char *p=text;
    while(*p&&i<MAX_ROWS){
        size_t n=strcspn(p,"\n");
        if(parse(p,n,&rows[i])){
            int y=i*36;
            ui_button(list,rows[i].name,1,y,242,22,choose,&rows[i]);
            lv_obj_t *detail=ui_label(list,rows[i].detail,3,y+22,238,14);
            lv_obj_set_style_text_font(detail,&lv_font_montserrat_12,0);i++;
        }
        p+=n;if(*p)p++;
    }
    if(!i){lv_obj_delete(list);ui_output(text);}
}
static void confirmed(lv_event_t *e){
    (void)e;
    const char *action=pending_action;
    request(action,(!strcmp(action,"forget")||!strcmp(action,"remove")||!strcmp(action,"down")||!strcmp(action,"disconnect"))?selected.id:NULL,NULL);
}
static void cancel_confirm(lv_event_t *e){(void)e;if(!strcmp(pending_action,"off"))options_view(NULL);else item_view();}
static void confirm(lv_event_t *e){
    pending_action=lv_event_get_user_data(e);clean();header("Confirm",cancel_confirm);
    ui_label(ui_body(),!strcmp(pending_action,"off")?"Turn off the radio? Active connections will stop.":(!strcmp(pending_action,"down")||!strcmp(pending_action,"disconnect"))?"Disconnect this device?":"Forget this saved connection?",4,29,242,42);
    ui_button(ui_body(),"Cancel",4,72,118,25,cancel_confirm,NULL);
    ui_button(ui_body(),"Confirm",126,72,120,25,confirmed,NULL);
}
static void password_done(const char *password){
    request(hidden_network?"hidden":"join",selected.id,password);
}
static void ip_back(lv_event_t *e){(void)e;item_view();}
static void gateway_done(const char *gateway){
    char value[128];snprintf(value,sizeof(value),"%s|%s",static_ip,gateway);
    request("static",selected.id,value);
}
static void address_done(const char *address){
    if(strlen(address)>=sizeof(static_ip)){ui_status("!");return;}
    snprintf(static_ip,sizeof(static_ip),"%s",address);
    ui_prompt("IPv4 gateway (optional)","",false,gateway_done);
}
static void static_prompt(lv_event_t *e){(void)e;ui_prompt("IPv4 address/prefix","",false,address_done);}
static void dns_done(const char *dns){request("dns",selected.id,dns);}
static void dns_prompt(lv_event_t *e){(void)e;ui_prompt("DNS IPv4 (comma separated)","",false,dns_done);}
static void ip_options(lv_event_t *e){
    (void)e;clean();header("IPv4 settings",ip_back);
    grid_button("DHCP",0,0,run_selected,"dhcp");grid_button("Static IP",1,0,static_prompt,NULL);
    grid_button("Auto DNS",0,1,run_selected,"auto-dns");grid_button("Custom DNS",1,1,dns_prompt,NULL);
    ui_label(ui_body(),"Reconnect to apply changes.",4,76,242,23);
}
static void join(lv_event_t *e){
    (void)e;hidden_network=false;
    if(!strncmp(selected.id,"open|",5)){request("join",selected.id,"");return;}
    if(!strncmp(selected.id,"unsupported|",12))return;
    ui_prompt("Wi-Fi password","",true,password_done);
}
static void hidden_name(const char *name){
    snprintf(hidden_ssid,sizeof(hidden_ssid),"%s",name);
    if(!*hidden_ssid)return;
    snprintf(selected.id,sizeof(selected.id),"%s|%s",pending_action,hidden_ssid);
    hidden_network=true;
    if(!strcmp(pending_action,"open"))request("hidden",selected.id,"");
    else ui_prompt("Wi-Fi password","",true,password_done);
}
static void hidden(lv_event_t *e){
    pending_action=lv_event_get_user_data(e);ui_prompt("Hidden network name","",false,hidden_name);
}
static void item_view(void){
    clean();header(selected.name,list_back);
    if(is_bt){
        three_button("Pair",0,0,run_selected,"pair");three_button("Connect",1,0,run_selected,"connect");three_button("Details",2,0,run_selected,"info");
        grid_button("Disconnect",0,1,confirm,"disconnect");grid_button("Forget",1,1,confirm,"remove");
        grid_button("Trust",0,2,run_selected,"trust");grid_button("Untrust",1,2,run_selected,"untrust");
    }else if(saved_view){
        grid_button("Connect",0,0,run_selected,"up");grid_button("Disconnect",1,0,confirm,"down");
        grid_button("Auto-join on",0,1,run_selected,"auto-on");grid_button("Auto-join off",1,1,run_selected,"auto-off");
        grid_button("IP setup",0,2,ip_options,NULL);grid_button("Forget",1,2,confirm,"forget");
        /* Replace the title row with a narrower label and a separate details action. */
        lv_obj_t *title=lv_obj_get_child(ui_body(),1);lv_obj_set_width(title,145);
        ui_button(ui_body(),"Details",181,2,67,23,run_selected,"detail");
    }else{
        ui_label(ui_body(),selected.detail,4,30,242,30);
        if(!strncmp(selected.id,"unsupported|",12)){
            ui_label(ui_body(),"Use a preconfigured network from Saved.",4,58,242,38);
        }else ui_button(ui_body(),"Join network",4,64,242,33,join,NULL);
    }
}
static void options_view(lv_event_t *e){
    (void)e;if(service_busy()){ui_status("Wait");return;}clean();header(is_bt?"Bluetooth options":"Wi-Fi options",main_back);
    grid_button("Turn on",0,0,run_action,"on");grid_button("Turn off",1,0,confirm,"off");
    if(is_bt){
        grid_button("Visible 2 min",0,1,run_action,"visible");grid_button("Hide device",1,1,run_action,"hidden");
        grid_button("Allow pairing",0,2,run_action,"pairable-on");grid_button("Block pairing",1,2,run_action,"pairable-off");
    }else{
        grid_button("Hidden open",0,1,hidden,"open");grid_button("Hidden WPA2",1,1,hidden,"psk");
        grid_button("Hidden WPA3",0,2,hidden,"sae");grid_button("Status",1,2,status_button,NULL);
    }
}
void network_settings_open(bool bluetooth){is_bt=bluetooth;main_view(true);}
