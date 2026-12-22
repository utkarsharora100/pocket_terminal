#include "ui.h"
#include "assets.h"
#include "apps.h"
#include "process.h"
#include "account_setup.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <ifaddrs.h>
#include <net/if.h>
#include <sys/socket.h>
static lv_obj_t *screen,*body,*header,*heading,*clock_label,*sprite,*status,*popup,*editor,*output;
static app_id current;
static text_done on_text;
static text_suggest on_suggest;
static lv_obj_t *suggestion_button,*prompt_title;
static char suggestion[2048];
static char theme[16]="Forest";
static int last_minute=-1;
static uint32_t mood_tick;
static bool mood_pending;
static bool online;
static uint32_t onboarding_tick,account_tick;
static bool has_network(void){
    struct ifaddrs *addrs=NULL;if(getifaddrs(&addrs))return false;bool found=false;
    for(struct ifaddrs *p=addrs;p;p=p->ifa_next)if(p->ifa_addr&&p->ifa_addr->sa_family==AF_INET&&(p->ifa_flags&IFF_UP)&&!(p->ifa_flags&IFF_LOOPBACK)){found=true;break;}
    freeifaddrs(addrs);return found;
}
static const app_entry *entry(app_id id){for(const app_entry *a=moss_apps;a->id!=APP_COUNT;a++)if(a->id==id)return a;return NULL;}
app_id ui_current(void){return current;}
lv_obj_t *ui_body(void){return body;}
static lv_obj_t *panel(lv_obj_t *parent,int x,int y,int w,int h){
    lv_obj_t *o=lv_obj_create(parent);lv_obj_remove_style_all(o);lv_obj_set_pos(o,x,y);lv_obj_set_size(o,w,h);
    lv_obj_set_style_bg_color(o,lv_color_white(),0);lv_obj_set_style_bg_opa(o,LV_OPA_COVER,0);lv_obj_remove_flag(o,LV_OBJ_FLAG_SCROLLABLE);return o;
}
lv_obj_t *ui_label(lv_obj_t *parent,const char *text,int x,int y,int w,int h){
    lv_obj_t *o=lv_label_create(parent);lv_obj_remove_style_all(o);lv_obj_set_style_text_font(o,&moss_hand,0);
    lv_obj_set_style_text_color(o,lv_color_black(),0);lv_obj_set_pos(o,x,y);lv_obj_set_width(o,w);
    if(h>0){lv_obj_set_height(o,h);lv_label_set_long_mode(o,LV_LABEL_LONG_MODE_DOTS);}
    lv_label_set_text(o,text);return o;
}
lv_obj_t *ui_button(lv_obj_t *parent,const char *text,int x,int y,int w,int h,lv_event_cb_t cb,void *data){
    lv_obj_t *o=lv_button_create(parent);lv_obj_remove_style_all(o);lv_obj_set_pos(o,x,y);lv_obj_set_size(o,w,h);
    lv_obj_set_style_bg_color(o,lv_color_white(),0);lv_obj_set_style_bg_opa(o,LV_OPA_COVER,0);lv_obj_set_style_border_color(o,lv_color_black(),0);
    lv_obj_set_style_border_width(o,1,0);lv_obj_set_style_radius(o,3,0);
    lv_obj_remove_flag(o,LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_t *label=ui_label(o,text,0,0,w-4,0);lv_obj_set_style_text_align(label,LV_TEXT_ALIGN_CENTER,0);lv_obj_set_height(label,h-1);lv_label_set_long_mode(label,LV_LABEL_LONG_MODE_DOTS);lv_obj_center(label);
    if(cb)lv_obj_add_event_cb(o,cb,LV_EVENT_CLICKED,data);
    return o;
}
static void go(lv_event_t *e){ui_open((app_id)(intptr_t)lv_event_get_user_data(e));}
static unsigned home_page;
static void change_home(lv_event_t *e){(void)e;home_page=1-home_page;ui_open(APP_HOME);}
static void show_home(void){
    int start=home_page?APP_SETTINGS:APP_GADGETS;
    int end=home_page?APP_COUNT:APP_SETTINGS;
    for(int i=start;i<end;i++){
        const app_entry *a=entry(i);int j=i-start;
        lv_obj_t *tile=ui_button(body,"",(j%4)*62+2,(j/4)*50+1,60,48,go,(void*)(intptr_t)i);
        lv_obj_set_style_border_width(tile,0,0);
        lv_obj_t *im=lv_image_create(tile);lv_image_set_src(im,a->icon);lv_obj_align(im,LV_ALIGN_TOP_MID,0,-1);
        lv_obj_t *label=ui_label(tile,a->name,0,29,58,18);lv_obj_set_style_text_align(label,LV_TEXT_ALIGN_CENTER,0);
    }
    ui_button(body,home_page?"Back":"More",188,51,60,48,change_home,NULL);
}
void ui_status(const char *text){
    lv_obj_set_style_text_font(status,&moss_hand,0);lv_label_set_text(status,text?text:"");
    lv_image_set_src(sprite,service_busy()?&moss_sprite_awake:&moss_sprite_wink);
    mood_tick=lv_tick_get();mood_pending=true;
}
void ui_menu_close(void){if(popup){lv_obj_delete(popup);popup=NULL;editor=NULL;on_text=NULL;on_suggest=NULL;suggestion_button=NULL;prompt_title=NULL;suggestion[0]=0;}}
void ui_open(app_id id){
    ui_menu_close();service_cancel();current=id;output=NULL;lv_obj_clean(body);lv_obj_scroll_to_y(body,0,LV_ANIM_OFF);
    const app_entry *a=entry(id);lv_label_set_text(heading,a?a->name:"Moss Mayhem");ui_status("");
    if(a&&a->open)a->open();else show_home();
}
static void menu_settings(lv_event_t *e){(void)e;settings_menu();}
static void menu_action(lv_event_t *e){(void)e;const app_entry *a=entry(current);ui_menu_close();if(a&&a->menu)a->menu();}
static void menu(lv_event_t *e){
    (void)e;if(popup){ui_menu_close();return;}
    popup=panel(screen,61,20,128,76);lv_obj_set_style_border_width(popup,1,0);
    ui_button(popup,"Home",3,3,122,22,go,(void*)(intptr_t)APP_HOME);
    ui_button(popup,"Settings",3,27,122,22,menu_settings,NULL);
    const app_entry *a=entry(current);if(a&&a->menu)ui_button(popup,"App actions",3,51,122,22,menu_action,NULL);
    else ui_button(popup,"Close",3,51,122,22,menu,NULL);
}
static void prompt_cancel(lv_event_t *e){(void)e;ui_menu_close();}
static void prompt_submit(lv_event_t *e){
    (void)e;if(!editor)return;
    char copy[2048];snprintf(copy,sizeof(copy),"%s",lv_textarea_get_text(editor));text_done done=on_text;
    ui_menu_close();if(done)done(copy);
}
static void update_suggestion(lv_event_t *e){
    (void)e;if(!on_suggest||!editor||!suggestion_button)return;
    const char *candidate=on_suggest(lv_textarea_get_text(editor));
    if(!candidate||!*candidate){
        suggestion[0]=0;lv_obj_add_flag(suggestion_button,LV_OBJ_FLAG_HIDDEN);
        lv_obj_remove_flag(prompt_title,LV_OBJ_FLAG_HIDDEN);return;
    }
    if(strcmp(suggestion,candidate)){
        snprintf(suggestion,sizeof(suggestion),"%s",candidate);
        const char *label=!strncmp(suggestion,"https://",8)?suggestion+8:suggestion;
        lv_label_set_text(lv_obj_get_child(suggestion_button,0),label);
    }
    lv_obj_add_flag(prompt_title,LV_OBJ_FLAG_HIDDEN);
    lv_obj_remove_flag(suggestion_button,LV_OBJ_FLAG_HIDDEN);
}
static void accept_suggestion(lv_event_t *e){
    (void)e;if(!editor||!*suggestion)return;
    char copy[sizeof(suggestion)];snprintf(copy,sizeof(copy),"%s",suggestion);
    lv_textarea_set_text(editor,copy);lv_textarea_set_cursor_pos(editor,LV_TEXTAREA_CURSOR_LAST);
}
static void prompt_create(const char *title,const char *initial,bool password,text_done done,text_suggest suggest){
    ui_menu_close();popup=panel(screen,0,0,250,122);
    prompt_title=ui_label(popup,title,3,0,141,18);
    ui_button(popup,"OK",146,0,50,21,prompt_submit,NULL);ui_button(popup,"Cancel",198,0,51,21,prompt_cancel,NULL);
    editor=lv_textarea_create(popup);lv_textarea_set_one_line(editor,true);
    /* A blinking cursor would trigger endless physical e-paper refreshes. */
    lv_obj_set_style_anim_duration(editor,0,LV_PART_CURSOR);
    lv_textarea_set_max_length(editor,2000);lv_textarea_set_password_mode(editor,password);
    lv_obj_set_style_text_font(editor,&lv_font_montserrat_12,0);lv_obj_set_style_pad_all(editor,2,0);
    lv_obj_set_size(editor,248,21);lv_obj_align(editor,LV_ALIGN_TOP_LEFT,1,21);
    lv_textarea_set_text(editor,initial?initial:"");
    lv_textarea_set_cursor_pos(editor,LV_TEXTAREA_CURSOR_LAST);
    /* The keyboard defaults to bottom alignment; keep the entire grid on screen. */
    lv_obj_t *kb=lv_keyboard_create(popup);
    lv_obj_set_size(kb,250,79);lv_obj_align(kb,LV_ALIGN_BOTTOM_MID,0,0);
    lv_obj_set_style_pad_all(kb,1,LV_PART_MAIN);
    lv_obj_set_style_pad_row(kb,1,LV_PART_MAIN);lv_obj_set_style_pad_column(kb,1,LV_PART_MAIN);
    lv_obj_set_style_border_width(kb,0,LV_PART_MAIN);
    lv_obj_set_style_bg_color(kb,lv_color_white(),LV_PART_MAIN);
    lv_obj_set_style_bg_color(kb,lv_color_white(),LV_PART_ITEMS);
    lv_obj_set_style_text_color(kb,lv_color_black(),LV_PART_ITEMS);
    lv_obj_set_style_border_color(kb,lv_color_black(),LV_PART_ITEMS);
    lv_obj_set_style_border_width(kb,1,LV_PART_ITEMS);lv_obj_set_style_radius(kb,2,LV_PART_ITEMS);
    lv_keyboard_set_popovers(kb,false);lv_keyboard_set_textarea(kb,editor);
    lv_obj_set_style_text_font(kb,&lv_font_montserrat_12,LV_PART_ITEMS);
    lv_obj_add_event_cb(kb,prompt_submit,LV_EVENT_READY,NULL);lv_obj_add_event_cb(kb,prompt_cancel,LV_EVENT_CANCEL,NULL);
    on_text=done;
    if(suggest&&!password){
        on_suggest=suggest;
        suggestion_button=ui_button(popup,"",1,0,143,21,accept_suggestion,NULL);
        lv_obj_add_flag(suggestion_button,LV_OBJ_FLAG_HIDDEN);
        lv_obj_add_event_cb(editor,update_suggestion,LV_EVENT_VALUE_CHANGED,NULL);
        update_suggestion(NULL);
    }
}
void ui_prompt(const char *title,const char *initial,bool password,text_done done){
    prompt_create(title,initial,password,done,NULL);
}
void ui_prompt_suggest(const char *title,const char *initial,text_done done,text_suggest suggest){
    prompt_create(title,initial,false,done,suggest);
}
void ui_output_clear(void){if(output){lv_obj_delete(output);output=NULL;}}
lv_obj_t *ui_output_image(const char *text,const lv_image_dsc_t *image){
    ui_output_clear();
    output=panel(body,2,29,246,72);lv_obj_set_style_border_width(output,1,0);lv_obj_add_flag(output,LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_scroll_dir(output,LV_DIR_VER);
    lv_obj_t *im=NULL;int y=2;if(image){im=lv_image_create(output);lv_image_set_src(im,image);lv_obj_set_pos(im,image->header.w>200?0:2,image->header.w>200?0:2);y+=image->header.h+2;}
    lv_obj_t *label=ui_label(output,text,3,y,237,0);lv_obj_set_style_text_font(label,&lv_font_montserrat_12,0);
    if(current==APP_TERMINAL){lv_obj_update_layout(output);lv_obj_scroll_to_y(output,lv_obj_get_scroll_bottom(output),LV_ANIM_OFF);}
    if(image&&image->header.w>200)lv_obj_remove_flag(output,LV_OBJ_FLAG_SCROLLABLE);
    return im;
}
void ui_output(const char *text){ui_output_image(text,NULL);}
static void result(bool ok,const char *text){ui_status(ok?"OK":"!");ui_output(text);}
void ui_request_cb(service_done done,const char *action,const char *a,const char *b,const char *c){
    if(service_busy()){ui_status("Wait");return;}
    if(service_start(done,action,a,b,c)){ui_status("...");ui_output("Working...");}
    else {ui_status("!");ui_output("Could not start service.");}
}
void ui_request(const char *action,const char *a,const char *b,const char *c){ui_request_cb(result,action,a,b,c);}
const char *ui_theme(void){return theme;}
void ui_set_theme(const char *name){
    snprintf(theme,sizeof(theme),"%s",name);
    lv_obj_set_style_border_width(header,!strcmp(theme,"Moon")?2:1,0);
    lv_obj_set_style_border_side(header,LV_BORDER_SIDE_BOTTOM,0);
    lv_obj_set_style_border_color(header,lv_color_black(),0);
}
static void theme_loaded(bool ok,const char *text){if(ok){char value[20];snprintf(value,sizeof(value),"%s",text);value[strcspn(value,"\r\n")]=0;ui_set_theme(value);}}
void ui_init(void){
    screen=panel(NULL,0,0,250,122);body=panel(screen,0,21,250,101);header=panel(screen,0,0,250,21);
    ui_button(header,"<",0,0,21,20,go,(void*)(intptr_t)APP_HOME);
    heading=ui_label(header,"Moss Mayhem",23,0,92,20);
    ui_button(header,"Menu",116,0,39,20,menu,NULL);
    status=ui_label(header,"",157,0,23,20);clock_label=ui_label(header,"--:--",181,0,40,20);
    sprite=lv_image_create(header);lv_image_set_src(sprite,&moss_sprite_idle);lv_obj_set_pos(sprite,228,1);
    ui_set_theme("Forest");lv_screen_load(screen);
    if(settings_first_run_pending()){
        settings_first_run();ui_request("setup-web","first-run",NULL,NULL);
    }else{
        ui_open(APP_HOME);service_start(theme_loaded,"get","theme",NULL,NULL);
    }
}
void ui_poll(void){
    service_poll();
    if(settings_first_run_visible()&&!service_busy()&&lv_tick_elaps(onboarding_tick)>=1000){
        onboarding_tick=lv_tick_get();
        if(!settings_first_run_pending()){
            ui_open(APP_HOME);service_start(theme_loaded,"get","theme",NULL,NULL);
        }
    }
    if(!popup&&!service_busy()&&lv_tick_elaps(account_tick)>=1000){
        account_tick=lv_tick_get();
        char url[512];
        if(account_setup_take(url,sizeof(url)))browser_open_url(url);
    }
    if(mood_pending&&!service_busy()&&lv_tick_elaps(mood_tick)>700){lv_image_set_src(sprite,&moss_sprite_idle);mood_pending=false;lv_obj_set_style_text_font(status,&lv_font_montserrat_12,0);lv_label_set_text(status,online?LV_SYMBOL_WIFI:"-");}
    time_t now=time(NULL);struct tm tm;
    if(localtime_r(&now,&tm)&&tm.tm_min!=last_minute){
        last_minute=tm.tm_min;online=has_network();if(!mood_pending&&!service_busy()){lv_obj_set_style_text_font(status,&lv_font_montserrat_12,0);lv_label_set_text(status,online?LV_SYMBOL_WIFI:"-");}char timebuf[8];strftime(timebuf,sizeof(timebuf),"%H:%M",&tm);lv_label_set_text(clock_label,timebuf);
    }
    if(terminal_poll()&&current==APP_TERMINAL)ui_output(terminal_text());
    player_active();alarm_poll();
}
void ui_shutdown(void){alarm_shutdown();service_cancel();terminal_close();player_stop();}
