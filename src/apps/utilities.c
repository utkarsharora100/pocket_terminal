#include "ui.h"
#include "apps.h"
#include "assets.h"
#include <stdio.h>
#include <string.h>

#define ITEMS 12
static char choices[ITEMS][768];
static void web(lv_event_t *e){browser_open_url(lv_event_get_user_data(e));}
static void portal(const char *description,const lv_image_dsc_t *art,const char *url){
    ui_button(ui_body(),"Open",2,2,120,25,web,(void*)url);
    ui_button(ui_body(),"Google sign in",126,2,122,25,web,"https://accounts.google.com/");
    ui_output_image(description,art);
}
void calendar_open(void){portal("Google Calendar: events and synced appointments.",&moss_calendar,"https://calendar.google.com/");}
void reminders_open(void){portal("Google Tasks: reminders, due dates and repeat tasks.",&moss_reminders,"https://calendar.google.com/calendar/u/0/r/tasks");}
void email_open(void){portal("Gmail: read, compose and manage mail.",&moss_email,"https://mail.google.com/");}

static lv_obj_t *result_list(void){
    ui_output_clear();
    lv_obj_t *list=lv_obj_create(ui_body());
    lv_obj_remove_style_all(list);lv_obj_set_pos(list,2,29);lv_obj_set_size(list,246,72);
    lv_obj_set_style_bg_color(list,lv_color_white(),0);lv_obj_set_style_bg_opa(list,LV_OPA_COVER,0);
    lv_obj_add_flag(list,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_scroll_dir(list,LV_DIR_VER);
    return list;
}
static void place_pick(lv_event_t *e){
    char value[768];snprintf(value,sizeof(value),"%s",(char*)lv_event_get_user_data(e));
    ui_open(APP_WEATHER);ui_request("weather-forecast",value,NULL,NULL);
}
static void headline_pick(lv_event_t *e){
    browser_open_url(lv_event_get_user_data(e));
}
/* The real service returns bounded tab-delimited rows. Never display a URL as a title. */
static void results(bool ok,const char *text,bool places){
    ui_status(ok?"OK":"!");
    if(!ok||!strchr(text,'\t')){ui_output(text);return;}
    lv_obj_t *list=result_list();const char *p=text;int count=0;
    while(*p&&count<ITEMS){
        size_t n=strcspn(p,"\n");const char *tab=memchr(p,'\t',n);
        if(tab&&n<sizeof(choices[0])&&tab>p){
            size_t len=places?n:(size_t)(tab-p);
            memcpy(choices[count],p,len);choices[count][len]=0;
            char label[250];size_t title=n-(size_t)(tab+1-p);
            if(title>=sizeof(label))title=sizeof(label)-1;
            memcpy(label,tab+1,title);label[title]=0;
            ui_button(list,label,1,count*35,242,34,places?place_pick:headline_pick,choices[count]);
            count++;
        }
        p+=n;if(*p)p++;
    }
    if(!count){lv_obj_delete(list);ui_output("No results.");}
}
static void places_result(bool ok,const char *text){results(ok,text,true);}
static void headlines_result(bool ok,const char *text){results(ok,text,false);}
static void city_text(const char *city){ui_open(APP_WEATHER);ui_request_cb(places_result,"weather-places",city,NULL,NULL);}
static void city(lv_event_t *e){(void)e;ui_prompt("City or postal code","",false,city_text);}
static void refresh(lv_event_t *e){(void)e;ui_open(APP_WEATHER);ui_request("weather-forecast","",NULL,NULL);}
void weather_open(void){
    ui_button(ui_body(),"City",2,2,120,25,city,NULL);
    ui_button(ui_body(),"Refresh",126,2,122,25,refresh,NULL);
    ui_output_image("Choose a city to see current weather and a two-day forecast.",&moss_weather);
}
static void news_feed(lv_event_t *e){const char *category=lv_event_get_user_data(e);ui_open(APP_NEWS);ui_request_cb(headlines_result,"news-headlines",category,NULL,NULL);}
void news_open(void){
    ui_button(ui_body(),"World",2,2,80,25,news_feed,"world");
    ui_button(ui_body(),"Tech",85,2,80,25,news_feed,"tech");
    ui_button(ui_body(),"Business",168,2,80,25,news_feed,"business");
    ui_output_image("Read the latest BBC headlines. Tap a headline to open its article.",&moss_news);
}
