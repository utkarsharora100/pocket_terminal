/* Compact e-paper radio workbench. All actual tool execution goes through services. */
#include "ui.h"
#include "apps.h"
#include "assets.h"
#include <stdio.h>
#include <string.h>

typedef enum {HOME, ADAPTER, CAPTURE, CONFIG, ARCHIVE, TOOLS, RESULT, SELECT, CONFIRM} radio_page;
typedef struct {const char *service,*action,*argument;} operation;
static radio_page page=HOME,return_page=HOME,picker_origin=CONFIG,save_origin=CONFIG;
static const operation *pending;
static const char *edit_key;
static char result_text[16384];
static char choices[12][16];
static lv_obj_t *results_list;
static void render(radio_page next);
static void nav(lv_event_t *e){if(!service_busy())render((radio_page)(intptr_t)lv_event_get_user_data(e));else ui_status("Wait");}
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
/* Black linework on white. Branching radio traces are drawn in native LVGL. */
static const lv_point_precise_t adapter_art[]={{0,9},{7,9},{12,1},{17,9},{26,9}};
static const lv_point_precise_t adapter_root[]={{12,1},{12,11},{6,14},{2,14}};
static const lv_point_precise_t capture_art[]={{0,6},{5,6},{8,0},{12,13},{16,3},{20,6},{26,6}};
static const lv_point_precise_t archive_art[]={{0,4},{10,4},{13,0},{26,0},{26,13},{0,13},{0,4}};
static const lv_point_precise_t archive_root[]={{5,9},{9,9},{12,5},{18,5}};
static const lv_point_precise_t tools_art[]={{0,12},{7,12},{12,5},{20,5},{25,0}};
static const lv_point_precise_t tools_root[]={{12,5},{15,13},{23,13}};
static void ink(lv_obj_t *tile,const lv_point_precise_t *points,uint32_t count,int x,int y){
    lv_obj_t *line=lv_line_create(tile);lv_line_set_points(line,points,count);
    lv_obj_set_pos(line,x,y);lv_obj_set_style_line_color(line,lv_color_black(),0);
    lv_obj_set_style_line_width(line,1,0);lv_obj_remove_flag(line,LV_OBJ_FLAG_CLICKABLE);
}
static void tile(const char *name,const char *detail,int c,int r,radio_page destination){
    lv_obj_t *tile=ui_button(ui_body(),"",2+c*124,2+r*49,122,47,nav,(void*)(intptr_t)destination);
    lv_obj_set_style_radius(tile,2,0);
    lv_obj_t *label=ui_label(tile,name,7,2,107,20);
    lv_obj_set_style_text_font(label,&moss_hand,0);
    lv_obj_t *sub=ui_label(tile,detail,7,25,108,17);
    lv_obj_set_style_text_font(sub,&lv_font_montserrat_12,0);
    if(destination==ADAPTER){ink(tile,adapter_art,5,89,5);ink(tile,adapter_root,4,89,5);}
    else if(destination==CAPTURE)ink(tile,capture_art,7,89,5);
    else if(destination==ARCHIVE){ink(tile,archive_art,7,89,5);ink(tile,archive_root,4,89,5);}
    else {ink(tile,tools_art,5,89,5);ink(tile,tools_root,3,89,5);}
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
    remove_last={"capture","delete",NULL},mon_start={"capture","adapter-start",NULL},mon_stop={"capture","adapter-stop",NULL};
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
static void render(radio_page next){
    page=next;reset_body();
    switch(page){
    case HOME:
        tile("Adapter","Monitor mode",0,0,ADAPTER);tile("Capture","Lab traffic",1,0,CAPTURE);
        tile("Archive","Read packets",0,1,ARCHIVE);tile("Tools","Drivers / modes",1,1,TOOLS);break;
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
        head("Lab capture settings",CAPTURE);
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
    case SELECT:
        head("Select adapter",picker_origin);
        button("Refresh",169,1,79,23,pick,NULL);
        ui_output("Reading wireless interfaces...");break;
    case RESULT:
        button("<",2,1,27,23,back,NULL);ui_label(ui_body(),"Tool report",33,2,130,20);
        button("Status",174,1,74,23,run,(void*)&status);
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
