#include "ui.h"
#include "apps.h"
#include "browser_history.h"
#include "browser_view.h"
#include <stdio.h>
#include <string.h>
static uint8_t pixels[104*64*2],full_pixels[BROWSER_PAGE_W*BROWSER_PAGE_H*2];
static lv_image_dsc_t image={.header={.magic=LV_IMAGE_HEADER_MAGIC,.cf=LV_COLOR_FORMAT_RGB565,.w=104,.h=64,.stride=208},.data_size=sizeof(pixels),.data=pixels};
static lv_image_dsc_t full_image={.header={.magic=LV_IMAGE_HEADER_MAGIC,.cf=LV_COLOR_FORMAT_RGB565,.w=BROWSER_PAGE_W,.h=BROWSER_PAGE_H,.stride=BROWSER_PAGE_W*2},.data_size=sizeof(full_pixels),.data=full_pixels};
static char last[2048],links[40][512];
static const char *mode="full";
static lv_obj_t *page_view;
static void tap(lv_event_t *e);
static void action(const char *cmd,const char *value);
static void text_input(const char *text);
static void search_input(const char *text){action("type_submit",text);}
static void clear_page(void){
    if(page_view){lv_obj_delete(page_view);page_view=NULL;}
}
static void loaded(bool success,const char *text){
    ui_status(success?"OK":"!");
    bool full=!strcmp(mode,"full");
    FILE *f=success?fopen(service_path(full?"page.rgb":"reader.rgb"),"rb"):NULL;
    if(f){
        size_t size=full?sizeof(full_pixels):sizeof(pixels);
        size_t n=fread(full?full_pixels:pixels,1,size,f);int extra=fgetc(f);fclose(f);
        if(n==size&&extra==EOF){
            lv_image_dsc_t *d=full?&full_image:&image;
            lv_image_cache_drop(d);
            if(full){
                ui_output_clear();
                if(!page_view){
                    page_view=lv_image_create(ui_body());
                    lv_obj_set_pos(page_view,0,BROWSER_PAGE_Y);
                    lv_obj_set_size(page_view,BROWSER_PAGE_W,BROWSER_PAGE_H);
                    lv_obj_add_flag(page_view,LV_OBJ_FLAG_CLICKABLE);
                    lv_obj_remove_flag(page_view,LV_OBJ_FLAG_SCROLLABLE);
                    lv_obj_add_event_cb(page_view,tap,LV_EVENT_SHORT_CLICKED,NULL);
                }
                lv_image_set_src(page_view,d);
                lv_obj_invalidate(page_view);
                if(!strncmp(text,"MOSS_FOCUS:search",17))ui_prompt("Search","",false,search_input);
                else if(!strncmp(text,"MOSS_FOCUS:text",15))ui_prompt("Type into field","",false,text_input);
                else if(!strncmp(text,"MOSS_FOCUS:password",19))ui_prompt("Password","",true,text_input);
            }else ui_output_image(text,d);
            return;
        }
    }
    clear_page();
    if(full&&success){ui_status("!");ui_output("No valid rendered frame. Restart the browser bridge.");}
    else ui_output(text);
}
static void action(const char *cmd,const char *value){
    if(strcmp(mode,"full")){ui_request_cb(loaded,"web",mode,cmd,value?value:"");return;}
    if(service_busy()){ui_status("Wait");return;}
    /* Keep the existing page visible while navigation runs. */
    if(service_start(loaded,"web",mode,cmd,value?value:""))ui_status("...");
    else{ui_status("!");clear_page();ui_output("Could not start browser service.");}
}
static void browse(const char *url){
    if(url!=last)snprintf(last,sizeof(last),"%s",url);
    if(!strcmp(mode,"lite"))ui_request_cb(loaded,"browse",url,NULL,NULL);else action("navigate",url);
}
static void tap(lv_event_t *e){
    lv_obj_t *im=lv_event_get_target(e);lv_indev_t *input=lv_event_get_indev(e);if(!input)input=lv_indev_active();if(!input)return;
    lv_point_t p;lv_indev_get_point(input,&p);lv_area_t a;lv_obj_get_coords(im,&a);
    int x=p.x-a.x1,y=p.y-a.y1;if(x<0||x>=BROWSER_PAGE_W||y<0||y>=BROWSER_PAGE_H)return;
    char value[40];snprintf(value,sizeof(value),"%.5f,%.5f",(x+.5)/BROWSER_PAGE_W,(y+.5)/BROWSER_PAGE_H);action("click",value);
}
static void enter(lv_event_t *e){(void)e;browser_history_load();ui_prompt_suggest("URL or search","",browse,browser_history_suggest);}
static void reload(lv_event_t *e){(void)e;if(!strcmp(mode,"lite")){if(*last)ui_request_cb(loaded,"browse",last,NULL,NULL);}else action("reload","");}
static void back(lv_event_t *e){(void)e;action("back","");}
static void scroll(lv_event_t *e){action("scroll",lv_event_get_user_data(e));}
static void text_input(const char *text){action("type",text);}
static void type(lv_event_t *e){(void)e;ui_prompt("Type into selected field","",false,text_input);}
static void submit(lv_event_t *e){(void)e;action("enter","");}
static void choose(lv_event_t *e){mode=lv_event_get_user_data(e);ui_open(APP_BROWSER);if(*last)browse(last);}
static void mode_menu(lv_event_t *e){(void)e;browser_menu();}
static void forward(lv_event_t *e){(void)e;action("forward","");}
/* Leave the actions menu before drawing browser results. */
static void menu_reload(lv_event_t *e){ui_open(APP_BROWSER);reload(e);}
static void menu_forward(lv_event_t *e){ui_open(APP_BROWSER);forward(e);}
static void menu_submit(lv_event_t *e){ui_open(APP_BROWSER);submit(e);}
static void menu_view(lv_event_t *e){(void)e;ui_open(APP_BROWSER);action("view","");}
static void menu_zoom(lv_event_t *e){(void)e;ui_open(APP_BROWSER);action("zoom","");}
static void menu_horizontal(lv_event_t *e){const char *amount=lv_event_get_user_data(e);ui_open(APP_BROWSER);action("scroll_x",amount);}
static void close_browser(lv_event_t *e){(void)e;ui_open(APP_BROWSER);ui_request("web","smart","close","");}
static void link_select(lv_event_t *e){const char *url=lv_event_get_user_data(e);ui_open(APP_BROWSER);browse(url);}
static void show_links(lv_event_t *e){
    (void)e;FILE *f=fopen(service_path("browser-links.txt"),"r");if(!f){ui_output("No rendered links yet.");return;}
    ui_output("Select a link from the rendered page.");
    lv_obj_t *list=lv_obj_create(ui_body());lv_obj_remove_style_all(list);lv_obj_set_pos(list,2,29);lv_obj_set_size(list,246,72);
    lv_obj_set_style_bg_color(list,lv_color_white(),0);lv_obj_set_style_bg_opa(list,LV_OPA_COVER,0);lv_obj_add_flag(list,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_scroll_dir(list,LV_DIR_VER);
    for(int i=0;i<40&&fgets(links[i],sizeof(links[i]),f);i++){
        links[i][strcspn(links[i],"\r\n")]=0;ui_button(list,links[i],1,i*25,242,24,link_select,links[i]);
    }fclose(f);
}
void browser_open_url(const char *url){
    if(service_busy()){ui_status("Wait");return;}
    mode="full";ui_open(APP_BROWSER);browse(url);
}
void browser_open(void){
    page_view=NULL;
    if(!strcmp(mode,"full")){
        ui_button(ui_body(),"URL",1,1,43,21,enter,NULL);ui_button(ui_body(),"<",45,1,30,21,back,NULL);
        ui_button(ui_body(),"Up",76,1,34,21,scroll,"-60");ui_button(ui_body(),"Down",111,1,46,21,scroll,"60");
        ui_button(ui_body(),"Type",158,1,44,21,type,NULL);ui_button(ui_body(),"Mode",203,1,46,21,mode_menu,NULL);
        ui_output("Enter an address or search query.");
    }else{
        ui_button(ui_body(),"URL",2,2,62,25,enter,NULL);ui_button(ui_body(),!strcmp(mode,"smart")?"Back":"Reload",66,2,64,25,!strcmp(mode,"smart")?back:reload,NULL);
        ui_button(ui_body(),"Links",132,2,60,25,show_links,NULL);ui_button(ui_body(),"Mode",194,2,54,25,mode_menu,NULL);
        ui_output("Enter a web address to read pages, view images and follow links.");
    }
}
void browser_menu(void){
    ui_open(APP_BROWSER);ui_output_clear();lv_obj_t *bar=lv_obj_create(ui_body());lv_obj_remove_style_all(bar);lv_obj_set_pos(bar,0,0);lv_obj_set_size(bar,250,28);
    lv_obj_remove_flag(bar,LV_OBJ_FLAG_SCROLLABLE);lv_obj_set_style_bg_color(bar,lv_color_white(),0);lv_obj_set_style_bg_opa(bar,LV_OPA_COVER,0);
    ui_button(bar,"Text",2,2,58,25,choose,"lite");ui_button(bar,"Reader",62,2,63,25,choose,"smart");ui_button(bar,"Page",127,2,56,25,choose,"full");ui_button(bar,"Close",185,2,63,25,close_browser,NULL);
    if(!strcmp(mode,"full")){
        ui_button(ui_body(),"Reload",3,32,80,28,menu_reload,NULL);
        ui_button(ui_body(),"Forward",85,32,80,28,menu_forward,NULL);
        ui_button(ui_body(),"Enter",167,32,80,28,menu_submit,NULL);
        ui_button(ui_body(),"Left",3,65,60,30,menu_horizontal,"-80");
        ui_button(ui_body(),"Fit",65,65,60,30,menu_zoom,NULL);
        ui_button(ui_body(),"Right",127,65,60,30,menu_horizontal,"80");
        ui_button(ui_body(),"View",189,65,58,30,menu_view,NULL);
    }else{
        ui_label(ui_body(),"Choose how websites are displayed.",4,32,242,34);
        ui_button(ui_body(),"Reload",4,70,75,25,menu_reload,NULL);
        if(strcmp(mode,"lite"))ui_button(ui_body(),"Forward",81,70,82,25,menu_forward,NULL);
    }
}
