#include "solomon.h"
#include "ui.h"
#include "network_settings.h"
#include "solomon_art.h"
#include "solomon_collection.h"
#include "solomon_fonts.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <time.h>
#define MAX 64
typedef struct {char id[65],name[33],art[16];int approved;} Row;
static Row rows[MAX],chosen;
static int count,page;
static lv_obj_t *message,*stage,*progress,*progress_text,*stop_button;
static bool execution,reviewing;
static char previous[256];
static uint32_t last_poll,motion_tick;
static lv_obj_t *motion_image;
static const char *motion_name="working";
static unsigned motion_frame;
static int last_event_stage=-1;
static char last_event_state[20];
static void motion_start(const char *name){
    if(!motion_image)return;
    motion_name=name;motion_frame=0;motion_tick=lv_tick_get();
    lv_image_set_src(motion_image,sol_motion_frame(name,0));
}
static void home(lv_event_t*e){(void)e;ui_open(APP_HOME);}
static void rack(lv_event_t*e){(void)e;ui_open(APP_GADGETS);}
static void terminal(lv_event_t*e){(void)e;ui_open(APP_TERMINAL);}
static void network(lv_event_t*e){(void)e;ui_open(APP_SETTINGS);}
static void clear(void){execution=false;motion_image=NULL;ui_output_clear();lv_obj_clean(ui_body());}
static void img(const lv_image_dsc_t *source,int x,int y){
    lv_obj_t *obj=lv_image_create(ui_body());lv_image_set_src(obj,source);lv_obj_set_pos(obj,x,y);
}
static void portal_result(bool ok,const char *text){ui_status(ok?"OK":"!");ui_output(text);}
static void close_portal(lv_event_t*e);
static void open_portal(lv_event_t*e){(void)e;clear();ui_button(ui_body(),"Close portal",2,2,120,25,close_portal,NULL);ui_button(ui_body(),"Workshop",124,2,124,25,home,NULL);ui_request_cb(portal_result,"solomon","portal",NULL,NULL);}
static void close_portal(lv_event_t*e){(void)e;ui_request("solomon","portal-stop",NULL,NULL);}
static void portal_menu(lv_event_t*e){(void)e;clear();ui_button(ui_body(),"Open LAN portal",2,2,125,25,open_portal,NULL);ui_button(ui_body(),"Close portal",129,2,119,25,close_portal,NULL);ui_output("Open only on trusted Wi-Fi. No password. Scripts require physical approval.");}
void solomon_home(void){
    execution=false;reviewing=false;time_t now=time(NULL);struct tm tm;unsigned hour=12;if(localtime_r(&now,&tm))hour=(unsigned)tm.tm_hour;img(sol_home_art(hour),0,0);
    lv_obj_set_style_text_font(lv_obj_get_child(ui_button(ui_body(),"TERMINAL",2,76,81,25,terminal,NULL),0),&sol_font_sign,0);
    lv_obj_set_style_text_font(lv_obj_get_child(ui_button(ui_body(),"RACK",85,76,80,25,rack,NULL),0),&sol_font_sign,0);
    lv_obj_set_style_text_font(lv_obj_get_child(ui_button(ui_body(),"RADIO",167,76,81,25,network,NULL),0),&sol_font_sign,0);
}
static const lv_image_dsc_t *instrument(const char *id){return sol_art_find(id)->image;}
static void render_page(void);
static void show_status(void);
static void stopped(lv_event_t*e){(void)e;if(!service_busy())service_start(NULL,"solomon","stop",NULL,NULL);}
static void show_log_result(bool ok,const char *text){(void)ok;ui_output(text);}
static void active(lv_event_t*e);
static void log_click(lv_event_t*e){(void)e;execution=false;clear();ui_button(ui_body(),"Run status",2,2,122,25,active,NULL);ui_button(ui_body(),"Home",126,2,122,25,home,NULL);ui_request_cb(show_log_result,"solomon","log",NULL,NULL);}
static void status_result(bool ok,const char *text){
    if(!execution||ui_current()!=APP_GADGETS)return;
    if(!ok){lv_label_set_text(message,text);return;}
    char raw[256];snprintf(raw,sizeof(raw),"%s",text);
    if(!strcmp(previous,raw))return;
    snprintf(previous,sizeof(previous),"%s",raw);
    char state[20],detail[120],progress_name[48];int n,total,pct;
    if(sscanf(raw,"%19[^\t]\t%d\t%d\t%d\t%47[^\t]\t%119[^\n]",state,&n,&total,&pct,progress_name,detail)!=6)return;
    if(n!=last_event_stage||strcmp(last_event_state,state)){
        last_event_stage=n;snprintf(last_event_state,sizeof(last_event_state),"%s",state);
        const char *event=!strcmp(state,"done")?"success":!strcmp(state,"failed")?"error":!strcmp(state,"stopped")?"stop":sol_art_find(chosen.art)->animation;
        motion_start(event);
    }
    char line[48];snprintf(line,sizeof(line),"%s %d/%d",state,n,total);
    lv_label_set_text(stage,line);lv_label_set_text(message,detail);
    // Never invent percentages from the number of stage markers.
    lv_label_set_text(progress_text,progress_name);
    if(pct>=0&&pct<=100){
        lv_obj_remove_flag(progress,LV_OBJ_FLAG_HIDDEN);
        lv_bar_set_value(progress,pct,LV_ANIM_OFF);
    }else{
        lv_obj_add_flag(progress,LV_OBJ_FLAG_HIDDEN);
    }
    if(strcmp(state,"running"))lv_obj_add_state(stop_button,LV_STATE_DISABLED);else lv_obj_remove_state(stop_button,LV_STATE_DISABLED);
}
static void show_status(void){
    clear();execution=true;reviewing=false;previous[0]=0;img(instrument(chosen.art),0,0);
    stage=ui_label(ui_body(),"Starting",92,0,130,19);lv_obj_set_style_text_font(stage,&sol_font_sign,0);
    message=ui_label(ui_body(),"Waiting for script",92,25,156,20);
    progress_text=ui_label(ui_body(),"Progress unknown",94,46,152,12);
    motion_image=lv_image_create(ui_body());lv_obj_set_pos(motion_image,224,0);
    last_event_stage=-1;last_event_state[0]=0;motion_start(sol_art_find(chosen.art)->animation);
    progress=lv_bar_create(ui_body());lv_obj_set_pos(progress,94,59);lv_obj_set_size(progress,152,12);
    lv_obj_set_style_bg_color(progress,lv_color_white(),LV_PART_MAIN);lv_obj_set_style_border_width(progress,1,LV_PART_MAIN);lv_obj_set_style_border_color(progress,lv_color_black(),LV_PART_MAIN);
    lv_obj_add_flag(progress,LV_OBJ_FLAG_HIDDEN);
    lv_obj_set_style_bg_color(progress,lv_color_black(),LV_PART_INDICATOR);lv_obj_set_style_radius(progress,0,LV_PART_MAIN);lv_obj_set_style_radius(progress,0,LV_PART_INDICATOR);
    ui_button(ui_body(),"Rack",2,76,75,25,rack,NULL);ui_button(ui_body(),"Logs",79,76,75,25,log_click,NULL);
    stop_button=ui_button(ui_body(),"STOP",156,76,92,25,stopped,NULL);
}
static void started(bool ok,const char *text){if(ok)show_status();else ui_output(text);}
static void run_approved(lv_event_t*e){(void)e;if(!reviewing||service_busy())return;reviewing=false;ui_request_cb(started,"solomon","approve",chosen.id,NULL);}
static void revoked(bool ok,const char *text){(void)text;if(ok)solomon_rack();}
static void revoke_click(lv_event_t*e){(void)e;if(!service_busy())ui_request_cb(revoked,"solomon","revoke",chosen.id,NULL);}
static void review_result(bool ok,const char *text){
    clear();reviewing=ok;ui_button(ui_body(),"Back",2,2,71,25,rack,NULL);
    if(ok){ui_button(ui_body(),chosen.approved?"Revoke":"Approve & run",75,2,173,25,chosen.approved?revoke_click:run_approved,NULL);}
    ui_output(text);
}
static void select_script(lv_event_t*e){
    if(service_busy())return;int idx=(int)(intptr_t)lv_event_get_user_data(e);if(idx<0||idx>=count)return;
    chosen=rows[idx];if(chosen.approved){ui_request_cb(started,"solomon","run",chosen.id,NULL);return;}clear();ui_button(ui_body(),"Back",2,2,80,25,rack,NULL);
    ui_request_cb(review_result,"solomon","review",chosen.id,NULL);
}
static void inspect(lv_event_t*e){
    if(service_busy())return;
    int idx=(int)(intptr_t)lv_event_get_user_data(e);
    if(idx<0||idx>=count)return;chosen=rows[idx];clear();
    ui_request_cb(review_result,"solomon","review",chosen.id,NULL);
}
static void next(lv_event_t*e){(void)e;page=(page+1)%((count+2)/3);render_page();}
static void active(lv_event_t*e){(void)e;show_status();}
static void render_page(void){
    clear();execution=false;reviewing=false;
    ui_button(ui_body(),"Portal",2,2,77,23,portal_menu,NULL);
    ui_button(ui_body(),"Refresh",81,2,81,23,rack,NULL);
    ui_button(ui_body(),"Active",164,2,84,23,active,NULL);
    if(!count){ui_label(ui_body(),"No instruments yet. Open Portal to add scripts.",4,32,241,45);return;}
    // Three instrument nameplates per page with a separate next switch.
    for(int i=0;i<3&&page*3+i<count;i++){
        int idx=page*3+i;
        lv_obj_t *tile=ui_button(ui_body(),rows[idx].name,2,27+i*24,171,23,select_script,(void*)(intptr_t)idx);
        lv_obj_t *name=lv_obj_get_child(tile,0);
        lv_obj_set_style_text_font(name,&sol_font_console,0);lv_obj_set_width(name,139);lv_obj_set_style_text_align(name,LV_TEXT_ALIGN_LEFT,0);lv_obj_align(name,LV_ALIGN_LEFT_MID,28,4);
        lv_obj_t *preview=lv_image_create(tile);lv_image_set_src(preview,sol_art_find(rows[idx].art)->thumb);lv_obj_set_pos(preview,2,1);lv_obj_remove_flag(preview,LV_OBJ_FLAG_CLICKABLE);
        ui_button(ui_body(),"?",175,27+i*24,33,23,inspect,(void*)(intptr_t)idx);
    }
    if(count>3)ui_button(ui_body(),">",210,27,38,72,next,NULL);
}
static void listed(bool ok,const char *text){
    if(ui_current()!=APP_GADGETS)return;
    if(!ok){ui_output(text);return;}
    count=0;page=0;const char *p=text;
    while(*p&&count<MAX){char line[140];size_t n=strcspn(p,"\n");if(n<sizeof(line)){memcpy(line,p,n);line[n]=0;
        Row row={0};if(sscanf(line,"%64[a-f0-9]\t%32[^\t]\t%15s\t%d",row.id,row.name,row.art,&row.approved)==4&&strlen(row.id)==64)rows[count++]=row;}
        p+=n;if(*p)p++;
    }render_page();
}
void solomon_rack(void){execution=false;reviewing=false;ui_request_cb(listed,"solomon","list",NULL,NULL);}
static void wifi_open(lv_event_t*e){(void)e;network_settings_open(false);}
static void bt_open(lv_event_t*e){(void)e;network_settings_open(true);}
void solomon_network(void){clear();img(instrument("radio"),0,0);ui_button(ui_body(),"Wi-Fi",90,3,158,30,wifi_open,NULL);ui_button(ui_body(),"Bluetooth",90,36,158,32,bt_open,NULL);ui_button(ui_body(),"Portal",90,70,158,30,portal_menu,NULL);}
void settings_menu(void){solomon_network();}
void solomon_menu(void){portal_menu(NULL);}
void solomon_poll(void){
    // One short three-frame sequence for a real stage/state transition.
    // No idle loops or progress-based repaint storm on e-paper.
    if(execution&&ui_current()==APP_GADGETS&&motion_image&&motion_frame<2&&lv_tick_elaps(motion_tick)>=1200){
        motion_frame++;motion_tick=lv_tick_get();
        lv_image_set_src(motion_image,sol_motion_frame(motion_name,motion_frame));
    }
    if(execution&&ui_current()==APP_GADGETS&&!service_busy()&&lv_tick_elaps(last_poll)>1000){
        last_poll=lv_tick_get();service_start(status_result,"solomon","status",NULL,NULL);
    }
}
