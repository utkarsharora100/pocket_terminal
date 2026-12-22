/* Compact e-paper radio workbench. All actual tool execution goes through services. */
#include "ui.h"
#include "apps.h"
#include "assets.h"
#include <stdio.h>
#include <string.h>

typedef enum {HOME, ADAPTER, CAPTURE, CONFIG, ARCHIVE, TOOLS, WIFI_AUDIT, BT_AUDIT, BT_SELECT, RESULT, SELECT, CONFIRM} radio_page;
typedef struct {const char *service,*action,*argument;} operation;
static radio_page page=HOME,return_page=HOME,picker_origin=CONFIG,save_origin=CONFIG,config_origin=CAPTURE;
static const operation *pending;
static const char *edit_key;
static char result_text[16384];
static char choices[12][32];
static lv_obj_t *results_list;
static void render(radio_page next);
static void nav(lv_event_t *e){if(!service_busy()){radio_page next=(radio_page)(intptr_t)lv_event_get_user_data(e);if(next==CONFIG && (page==CAPTURE||page==WIFI_AUDIT))config_origin=page;render(next);}else ui_status("Wait");}
static void back(lv_event_t *e){(void)e;if(!service_busy())render(return_page);}
static void reset_body(void){ui_output_clear();lv_obj_clean(ui_body());results_list=NULL;}
static void button(const char *name,int x,int y,int w,int h,lv_event_cb_t cb,void *data){
    ui_button(ui_body(),name,x,y,w,h,cb,data);
}
static void head(const char *title,radio_page destination){
    button("<",2,1,27,23,nav,(void*)(intptr_t)destination);
    lv_obj_t *label=ui_label(ui_body(),title,33,2,214,20);
    lv_obj_set_style_text_font(label,&moss_hand,0);
}
static void grid(const char *name,int c,int r,lv_event_cb_t cb,void *data){
    button(name,2+124*c,27+24*r,122,23,cb,data);
}
/* Use exactly the same illustrated, borderless tile as the Moss launcher. */
static void tile(const char *name,const lv_image_dsc_t *art,int c,int r,radio_page destination){
    ui_icon_tile(ui_body(),name,art,2+c*82,1+r*50,80,48,nav,(void*)(intptr_t)destination);
}
static void result(bool ok,const char *text){
    ui_status(ok?"OK":"!");
    snprintf(result_text,sizeof(result_text),"%s",text);
    render(RESULT);
}
static void launch(const operation *op){
    if(service_busy()){ui_status("Wait");return;}
    return_page=page==RESULT?return_page:page;
    if(page==CONFIRM) return_page=(op->service && !strcmp(op->service,"capture") && !strncmp(op->action,"adapter-",8))?ADAPTER:
                                   (!strcmp(op->action,"delete")?ARCHIVE:CAPTURE);
    snprintf(result_text,sizeof(result_text),"Working...");render(RESULT);ui_status("...");
    if(!service_start(result,op->service,op->action,op->argument,NULL))result(false,"Could not start service.");
}
static void run(lv_event_t *e){launch(lv_event_get_user_data(e));}
static void confirm_run(lv_event_t *e){(void)e;if(pending)launch(pending);}
static void confirm(lv_event_t *e){
    pending=lv_event_get_user_data(e);
    return_page=page;
    render(CONFIRM);
}
static const operation interfaces={"radio","interfaces",NULL},modes={"radio","capabilities",NULL},
    driver={"radio","driver",NULL},airmon={"radio-tools","list",NULL},check={"radio-tools","check",NULL},
    nexmon={"radio-tools","nexmon",NULL},review={"capture","config",NULL},start={"capture","start",NULL},
    stop={"capture","stop",NULL},status={"capture","status",NULL},archive={"capture","archive",NULL},
    tcp={"capture","tcpdump",NULL},shark={"capture","tshark",NULL},path={"capture","path",NULL},
    remove_last={"capture","delete",NULL},mon_start={"capture","adapter-start",NULL},mon_stop={"capture","adapter-stop",NULL},
    wifi_ap={"wifi-audit","ap",NULL},wifi_baseline={"wifi-audit","save",NULL},wifi_compare={"wifi-audit","compare",NULL},
    wifi_profile={"wifi-audit","profile",NULL},wifi_frames={"wifi-audit","frames",NULL},
    bt_controller={"bt-audit","controller",NULL},bt_pairing={"bt-audit","pairing",NULL},bt_device={"bt-audit","device",NULL},
    bt_gatt={"bt-audit","gatt",NULL},bt_hci={"bt-audit","hci",NULL};
static void config_done(bool ok,const char *text){return_page=save_origin;result(ok,text);}
static void save(const char *key,const char *value){
    if(service_busy()){ui_status("Wait");return;}
    save_origin=page==SELECT?picker_origin:CONFIG;
    ui_status("...");
    if(!service_start(config_done,"capture","set",key,value))result(false,"Could not save setting.");
}
static void typed(const char *value){save(edit_key,value);}
static void edit(lv_event_t *e){
    edit_key=lv_event_get_user_data(e);
    const char *title=!strcmp(edit_key,"bssid")?"Authorized lab BSSID":!strcmp(edit_key,"channel")?"Channel (1-196)":"Interface name";
    ui_prompt(title,"",false,typed);
}
static void method(lv_event_t *e){save("method",lv_event_get_user_data(e));}
static void duration(lv_event_t *e){save("duration",lv_event_get_user_data(e));}
static void selected(lv_event_t *e){save("interface",lv_event_get_user_data(e));}
static void adapter_list(bool ok,const char *text){
    ui_status(ok?"OK":"!");
    if(!ok){return_page=CONFIG;result(false,text);return;}
    ui_output_clear();
    if(results_list)lv_obj_delete(results_list);
    results_list=lv_obj_create(ui_body());lv_obj_remove_style_all(results_list);
    lv_obj_set_pos(results_list,2,29);lv_obj_set_size(results_list,246,72);
    lv_obj_add_flag(results_list,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_scroll_dir(results_list,LV_DIR_VER);
    const char *p=text;int count=0;
    while(*p&&count<12){
        size_t len=strcspn(p,"\n");const char *sep=memchr(p,'\t',len);
        if(sep && sep>p && (size_t)(sep-p)<sizeof(choices[0])){
            size_t n=(size_t)(sep-p);
            memcpy(choices[count],p,n);choices[count][n]=0;
            char title[64];snprintf(title,sizeof(title),"%s | %.*s",choices[count],(int)(len-n-1),sep+1);
            ui_button(results_list,title,1,count*24,242,23,selected,choices[count]);count++;
        }
        p+=len;if(*p)p++;
    }
    if(!count){lv_obj_delete(results_list);results_list=NULL;ui_output(text);}
}
static void pick(lv_event_t *e){
    (void)e;if(service_busy()){ui_status("Wait");return;}
    if(page!=SELECT)picker_origin=page;
    render(SELECT);ui_request_cb(adapter_list,"radio-tools","choices",NULL,NULL);
}
static void bt_selection_done(bool ok,const char *text){return_page=BT_AUDIT;result(ok,text);}
static void bt_selected(lv_event_t *e){
    if(service_busy()){ui_status("Wait");return;}
    if(!service_start(bt_selection_done,"bt-audit","select",lv_event_get_user_data(e),NULL))result(false,"Could not select device.");
}
static void bt_list(bool ok,const char *text){
    ui_status(ok?"OK":"!");
    if(!ok){return_page=BT_AUDIT;result(false,text);return;}
    ui_output_clear();
    if(results_list)lv_obj_delete(results_list);
    results_list=lv_obj_create(ui_body());lv_obj_remove_style_all(results_list);
    lv_obj_set_pos(results_list,2,29);lv_obj_set_size(results_list,246,72);
    lv_obj_add_flag(results_list,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_scroll_dir(results_list,LV_DIR_VER);
    const char *p=text;int count=0;
    while(*p&&count<12){
        size_t len=strcspn(p,"\n");const char *sep=memchr(p,'\t',len);
        if(sep&&sep>p&&(size_t)(sep-p)<sizeof(choices[0])){
            size_t n=(size_t)(sep-p);memcpy(choices[count],p,n);choices[count][n]=0;
            char title[80];snprintf(title,sizeof(title),"%.*s | %s",(int)(len-n-1),sep+1,choices[count]);
            ui_button(results_list,title,1,count*24,242,23,bt_selected,choices[count]);count++;
        }
        p+=len;if(*p)p++;
    }
    if(!count){lv_obj_delete(results_list);results_list=NULL;ui_output(text);}
}
static void bt_pick(lv_event_t *e){
    (void)e;if(service_busy()){ui_status("Wait");return;}
    render(BT_SELECT);ui_request_cb(bt_list,"bt-audit","paired",NULL,NULL);
}
static void render(radio_page next){
    page=next;reset_body();
    switch(page){
    case HOME:
        tile("Adapter",&moss_radio,0,0,ADAPTER);tile("Capture",&moss_capture,1,0,CAPTURE);tile("Archive",&moss_archive,2,0,ARCHIVE);
        tile("Tools",&moss_toolkit,0,1,TOOLS);tile("Wi-Fi audit",&moss_wifi_audit,1,1,WIFI_AUDIT);tile("BT audit",&moss_bluetooth_audit,2,1,BT_AUDIT);break;
    case ADAPTER:
        head("Adapter control",HOME);
        grid("Interfaces",0,0,run,(void*)&interfaces);grid("Pick adapter",1,0,pick,NULL);
        grid("Monitor ON",0,1,confirm,(void*)&mon_start);grid("Monitor OFF",1,1,confirm,(void*)&mon_stop);
        grid("Airmon status",0,2,run,(void*)&airmon);grid("Check conflicts",1,2,run,(void*)&check);break;
    case CAPTURE:
        head("Capture",HOME);
        grid("Configure",0,0,nav,(void*)(intptr_t)CONFIG);grid("Review",1,0,run,(void*)&review);
        grid("Start",0,1,confirm,(void*)&start);grid("Stop",1,1,run,(void*)&stop);
        grid("Status",0,2,run,(void*)&status);grid("Archive",1,2,nav,(void*)(intptr_t)ARCHIVE);break;
    case CONFIG:
        head("Lab capture settings",config_origin);
        grid("Pick adapter",0,0,pick,NULL);grid("Lab BSSID",1,0,edit,"bssid");
        grid("Channel",0,1,edit,"channel");grid("Survey CSV",1,1,method,"survey");
        button("15s",2,75,49,24,duration,"15");button("30s",53,75,49,24,duration,"30");
        button("60s",104,75,49,24,duration,"60");button("PCAP",155,75,93,24,method,"pcap");break;
    case ARCHIVE:
        head("Capture archive",HOME);
        grid("List captures",0,0,run,(void*)&archive);grid("File location",1,0,run,(void*)&path);
        grid("tcpdump",0,1,run,(void*)&tcp);grid("TShark",1,1,run,(void*)&shark);
        grid("Delete latest",0,2,confirm,(void*)&remove_last);grid("Status",1,2,run,(void*)&status);break;
    case TOOLS:
        head("Radio toolkit",HOME);
        grid("Interfaces",0,0,run,(void*)&interfaces);grid("Modes",1,0,run,(void*)&modes);
        grid("Driver",0,1,run,(void*)&driver);grid("Nexmon",1,1,run,(void*)&nexmon);
        grid("Airmon status",0,2,run,(void*)&airmon);grid("Check conflicts",1,2,run,(void*)&check);break;
    case WIFI_AUDIT:
        head("Wi-Fi audit",HOME);
        grid("Lab AP",0,0,run,(void*)&wifi_ap);grid("Local profile",1,0,run,(void*)&wifi_profile);
        grid("Save baseline",0,1,run,(void*)&wifi_baseline);grid("Compare",1,1,run,(void*)&wifi_compare);
        grid("Frame counts",0,2,run,(void*)&wifi_frames);grid("Lab target",1,2,nav,(void*)(intptr_t)CONFIG);break;
    case BT_AUDIT:
        head("Bluetooth audit",HOME);
        grid("Controller",0,0,run,(void*)&bt_controller);grid("Pairing policy",1,0,run,(void*)&bt_pairing);
        grid("Pick device",0,1,bt_pick,NULL);grid("Device info",1,1,run,(void*)&bt_device);
        grid("GATT flags",0,2,run,(void*)&bt_gatt);grid("HCI (8s)",1,2,run,(void*)&bt_hci);break;
    case BT_SELECT:
        head("Paired lab devices",BT_AUDIT);ui_output("Reading paired devices...");break;
    case SELECT:
        head("Select adapter",picker_origin);
        button("Refresh",169,1,79,23,pick,NULL);
        ui_output("Reading wireless interfaces...");break;
    case RESULT:
        button("<",2,1,27,23,back,NULL);
        if(return_page==WIFI_AUDIT||return_page==BT_AUDIT)ui_label(ui_body(),"Audit report",33,2,214,20);
        else{ui_label(ui_body(),"Tool report",33,2,130,20);button("Status",174,1,74,23,run,(void*)&status);}
        ui_output(result_text[0]?result_text:"Working...");break;
    case CONFIRM:{
        button("<",2,1,27,23,back,NULL);ui_label(ui_body(),"Confirm",33,2,190,20);
        const char *message=pending==&start?"Start passive capture only on the authorized lab AP?":
            pending==&remove_last?"Permanently delete the latest saved capture?":
            pending==&mon_start?"Enable monitor mode on the selected idle adapter?":
            "Stop monitor mode on the selected adapter?";
        ui_label(ui_body(),message,5,28,238,40);
        button("Cancel",2,74,121,24,back,NULL);button("Confirm",126,74,122,24,confirm_run,NULL);break;
    }}
}
void radio_open(void){result_text[0]=0;render(HOME);}
void radio_menu(void){if(!service_busy())render(HOME);}
