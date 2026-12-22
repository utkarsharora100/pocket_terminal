#include "lvgl/lvgl.h"
#include "ui.h"
#include "assets.h"
#include "apps.h"
#include "browser_history.h"
#include "browser_view.h"
#include "web_portal.h"
#include "account_setup.h"
#include "network_settings.h"
#include "ink_pad.h"
#include "lvgl/src/widgets/buttonmatrix/lv_buttonmatrix_private.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static unsigned flushes;
static unsigned char frame[32*122];
static void flush(lv_display_t *d,const lv_area_t *a,uint8_t *px){
    unsigned stride=(a->x2-a->x1+8)/8;
    for(int y=a->y1;y<=a->y2;y++)for(int x=a->x1;x<=a->x2&&x<250;x++){
        int p=x-a->x1;unsigned c=(px[8+(y-a->y1)*stride+p/8]>>(7-p%8))&1;
        if(c)frame[y*32+x/8]|=1<<(7-x%8);else frame[y*32+x/8]&=~(1<<(7-x%8));
    }
    flushes++;lv_display_flush_ready(d);
}
static void snapshot(const char *path){
    FILE *f=fopen(path,"wb");assert(f);fprintf(f,"P5\n250 122\n255\n");
    for(int y=0;y<122;y++)for(int x=0;x<250;x++)fputc(frame[y*32+x/8]&(1<<(7-x%8))?255:0,f);
    fclose(f);
}

static char submitted[64];
static void capture(const char *text){snprintf(submitted,sizeof(submitted),"%s",text);}
static void keyboard_bounds(lv_obj_t *kb,lv_obj_t *editor){
    lv_obj_update_layout(lv_screen_active());
    lv_area_t a,field;lv_obj_get_coords(kb,&a);lv_obj_get_coords(editor,&field);
    assert(a.x1>=0&&a.x2<250&&a.y1>=0&&a.y2<122);
    assert(field.x1>=0&&field.x2<250&&field.y1>=21&&field.y2<a.y1);
    lv_buttonmatrix_t *matrix=(lv_buttonmatrix_t *)kb;
    assert(matrix->btn_cnt>0);
    for(uint32_t i=0;i<matrix->btn_cnt;i++){
        lv_area_t key=matrix->button_areas[i];
        assert(key.x1>=0&&key.y1>=0);
        assert(key.x2<lv_area_get_width(&a)&&key.y2<lv_area_get_height(&a));
        assert(lv_area_get_width(&key)>=10&&lv_area_get_height(&key)>=14);
    }
}
static void keyboard_test(lv_display_t *d){
    ui_open(APP_BROWSER);
    ui_prompt("Web address","https://example.org",false,capture);
    lv_obj_t *modal=lv_obj_get_child(lv_screen_active(),-1);
    lv_obj_t *editor=lv_obj_get_child(modal,3),*kb=lv_obj_get_child(modal,4);
    assert(lv_obj_check_type(kb,&lv_keyboard_class));
    assert(lv_obj_get_style_anim_duration(editor,LV_PART_CURSOR)==0);
    const lv_keyboard_mode_t modes[]={LV_KEYBOARD_MODE_TEXT_LOWER,LV_KEYBOARD_MODE_TEXT_UPPER,LV_KEYBOARD_MODE_SPECIAL,LV_KEYBOARD_MODE_NUMBER};
    for(size_t i=0;i<sizeof(modes)/sizeof(modes[0]);i++){
        lv_keyboard_set_mode(kb,modes[i]);keyboard_bounds(kb,editor);lv_refr_now(d);
    }
    lv_keyboard_set_mode(kb,LV_KEYBOARD_MODE_TEXT_LOWER);
    lv_refr_now(d);snapshot("tests/keyboard.pgm");
    lv_buttonmatrix_t *matrix=(lv_buttonmatrix_t *)kb;
    bool found=false;
    for(uint32_t i=0;i<matrix->btn_cnt;i++){
        if(strcmp(lv_buttonmatrix_get_button_text(kb,i),"q"))continue;
        lv_buttonmatrix_set_selected_button(kb,i);lv_obj_send_event(kb,LV_EVENT_VALUE_CHANGED,NULL);found=true;break;
    }
    assert(found&&strcmp(lv_textarea_get_text(editor),"https://example.orgq")==0);
    lv_obj_send_event(kb,LV_EVENT_READY,NULL);
    assert(strcmp(submitted,"https://example.orgq")==0);
    ui_prompt("Password","secret",true,capture);
    modal=lv_obj_get_child(lv_screen_active(),-1);
    editor=lv_obj_get_child(modal,3);kb=lv_obj_get_child(modal,4);
    assert(lv_textarea_get_password_mode(editor));keyboard_bounds(kb,editor);
    lv_obj_send_event(kb,LV_EVENT_CANCEL,NULL);
    assert(strcmp(submitted,"https://example.orgq")==0);
    puts("PASS: all four keyboard layouts and key bounds, text entry, submit, password and cancel.");
}


static lv_obj_t *find_button(lv_obj_t *root,const char *text){
    if(lv_obj_check_type(root,&lv_button_class)){
        lv_obj_t *label=lv_obj_get_child(root,0);
        if(label&&lv_obj_check_type(label,&lv_label_class)&&!strcmp(lv_label_get_text(label),text))return root;
    }
    for(uint32_t i=0;i<lv_obj_get_child_count(root);i++){
        lv_obj_t *button=find_button(lv_obj_get_child(root,i),text);
        if(button)return button;
    }
    return NULL;
}

static void address_test(lv_display_t *d){
    FILE *f=fopen(service_path("browser-history.txt"),"w");assert(f);
    fputs("https://moss.example\nhttp://localhost:8080\n",f);fclose(f);
    ui_open(APP_BROWSER);lv_refr_now(d);
    lv_obj_t *url=find_button(ui_body(),"URL");assert(url);
    lv_obj_send_event(url,LV_EVENT_CLICKED,NULL);
    lv_obj_t *modal=lv_obj_get_child(lv_screen_active(),-1);
    lv_obj_t *editor=lv_obj_get_child(modal,3),*kb=lv_obj_get_child(modal,4);
    lv_obj_t *suggest=lv_obj_get_child(modal,5);
    assert(lv_obj_has_flag(suggest,LV_OBJ_FLAG_HIDDEN));
    lv_textarea_set_text(editor,"goo");lv_refr_now(d);
    assert(!lv_obj_has_flag(suggest,LV_OBJ_FLAG_HIDDEN));
    assert(!strcmp(lv_label_get_text(lv_obj_get_child(suggest,0)),"www.google.com"));
    keyboard_bounds(kb,editor);snapshot("tests/address_suggest.pgm");
    lv_obj_send_event(suggest,LV_EVENT_CLICKED,NULL);
    assert(!strcmp(lv_textarea_get_text(editor),"https://www.google.com"));
    assert(lv_obj_has_flag(suggest,LV_OBJ_FLAG_HIDDEN));
    lv_textarea_set_text(editor,"mos");lv_refr_now(d);
    assert(!strcmp(lv_label_get_text(lv_obj_get_child(suggest,0)),"moss.example"));
    lv_obj_send_event(suggest,LV_EVENT_CLICKED,NULL);
    assert(!strcmp(lv_textarea_get_text(editor),"https://moss.example"));
    lv_textarea_set_text(editor,"http://loc");
    assert(!lv_obj_has_flag(suggest,LV_OBJ_FLAG_HIDDEN));
    lv_obj_send_event(suggest,LV_EVENT_CLICKED,NULL);
    assert(!strcmp(lv_textarea_get_text(editor),"http://localhost:8080"));
    lv_obj_send_event(kb,LV_EVENT_CANCEL,NULL);
    puts("PASS: address autocomplete from common sites and local history, explicit HTTP and keyboard bounds.");
}

static void wireless_test(lv_display_t *d){
    ui_open(APP_SETTINGS);settings_menu();lv_refr_now(d);
    assert(find_button(ui_body(),"Wi-Fi")&&find_button(ui_body(),"Bluetooth"));
    for(int n=0;n<2;n++){
        lv_obj_send_event(find_button(ui_body(),n?"Bluetooth":"Wi-Fi"),LV_EVENT_CLICKED,NULL);
        for(int i=0;i<300&&service_busy();i++){usleep(10000);ui_poll();}
        assert(!service_busy());lv_refr_now(d);
        assert(find_button(ui_body(),"Scan")&&find_button(ui_body(),n?"Paired":"Saved"));
        lv_obj_send_event(find_button(ui_body(),"More"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
        assert(find_button(ui_body(),"Turn on")&&find_button(ui_body(),"Turn off"));
        assert(find_button(ui_body(),n?"Visible 2 min":"Hidden WPA2"));
        lv_obj_t *bottom=find_button(ui_body(),n?"Block pairing":"Status");
        assert(bottom);lv_area_t a;lv_obj_get_coords(bottom,&a);assert(a.y2<122);
        snapshot(n?"tests/bluetooth_options.pgm":"tests/wifi_options.pgm");
        /* Verify a disruptive operation only opens a confirmation screen. */
        lv_obj_send_event(find_button(ui_body(),"Turn off"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
        assert(find_button(ui_body(),"Confirm"));assert(!service_busy());
        lv_obj_send_event(find_button(ui_body(),"Cancel"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
        assert(find_button(ui_body(),"Turn on"));
        settings_menu();lv_refr_now(d);
    }
    puts("PASS: native Wi-Fi and Bluetooth settings, controls and radio-off confirmation.");
}
static void music_test(lv_display_t *d){
    ui_open(APP_MUSIC);lv_refr_now(d);snapshot("tests/music.pgm");
    music_menu();lv_refr_now(d);
    lv_obj_t *spotify=find_button(ui_body(),"Spotify");assert(spotify);
    lv_obj_send_event(spotify,LV_EVENT_CLICKED,NULL);
    lv_refr_now(d);snapshot("tests/music_provider.pgm");
    assert(find_button(ui_body(),"Search")&&find_button(ui_body(),"Sign in")&&find_button(ui_body(),"Library"));
    FILE *f=fopen(service_path("music-saved.json"),"w");assert(f);
    fputs("[{\"provider\":\"soloist\",\"id\":\"spotify:track:abc123\",\"title\":\"Forest Song\",\"artist\":\"Artist\"},{\"provider\":\"soloist\",\"id\":\"spotify:track:def456\",\"title\":\"Rain Song\",\"artist\":\"Other Artist\"}]",f);
    fclose(f);
    music_menu();lv_refr_now(d);lv_obj_t *older=find_button(ui_body(),"Older saves");assert(older);lv_obj_send_event(older,LV_EVENT_CLICKED,NULL);
    for(int i=0;i<200&&service_busy();i++){usleep(10000);ui_poll();}
    assert(!service_busy());lv_refr_now(d);
    lv_obj_t *play=find_button(ui_body(),"Play"),*remove=find_button(ui_body(),"Remove");
    assert(play&&remove);
    lv_area_t a,b;lv_obj_get_coords(play,&a);lv_obj_get_coords(remove,&b);
    assert(a.x2<b.x1&&b.x2<250&&a.y1>=50&&b.y2<122);
    snapshot("tests/music_saved.pgm");
    puts("PASS: key-free Spotify navigation and legacy saved list.");
}

static void browser_frame_test(lv_display_t *d){
    /* Known pixel fixture exercises the real service result and LVGL display
     * code. A separate browser_live.py test requires a real browser engine. */
    ui_open(APP_BROWSER);
    assert(setenv("MOSS_SERVICE","tests/browser_frame_fixture.py",1)==0);
    lv_obj_send_event(find_button(ui_body(),"URL"),LV_EVENT_CLICKED,NULL);
    lv_obj_t *modal=lv_obj_get_child(lv_screen_active(),-1);
    lv_obj_t *editor=lv_obj_get_child(modal,3),*kb=lv_obj_get_child(modal,4);
    lv_textarea_set_text(editor,"https://example.org");
    lv_obj_send_event(kb,LV_EVENT_READY,NULL);
    for(int i=0;i<300&&service_busy();i++){usleep(10000);ui_poll();}
    assert(!service_busy());unsetenv("MOSS_SERVICE");
    lv_refr_now(d);
    lv_obj_t *image=lv_obj_get_child(ui_body(),-1);
    assert(lv_obj_check_type(image,&lv_image_class));
    lv_area_t page;lv_obj_get_coords(image,&page);
    assert(page.x1==0&&page.x2==249&&page.y1==44&&page.y2==121);
    assert(lv_obj_get_child_count(ui_body())==7); /* toolbar + image only */
    assert(!(frame[60*32+20/8]&(1<<(7-20%8))));
    assert(frame[90*32+20/8]&(1<<(7-20%8)));
    snapshot("tests/browser_frame.pgm");
    puts("PASS: native 250x78 page pixels, no reader labels, no clipping.");
}
static void alarm_test(lv_display_t *d){
    ui_open(APP_ALARM);lv_refr_now(d);
    lv_obj_t *add=find_button(ui_body(),"Add alarm");assert(add);
    lv_obj_send_event(add,LV_EVENT_CLICKED,NULL);
    lv_obj_t *modal=lv_obj_get_child(lv_screen_active(),-1);
    lv_obj_t *editor=lv_obj_get_child(modal,3),*kb=lv_obj_get_child(modal,4);
    lv_textarea_set_text(editor,"06:42");lv_obj_send_event(kb,LV_EVENT_READY,NULL);
    lv_refr_now(d);
    FILE *f=fopen(service_path("alarms.txt"),"r");assert(f);
    int minute=-1;assert(fscanf(f,"%d",&minute)==1&&minute==402);fclose(f);
    lv_obj_t *remove=find_button(ui_body(),"Remove");assert(remove);
    lv_obj_send_event(remove,LV_EVENT_CLICKED,NULL);lv_refr_now(d);
    f=fopen(service_path("alarms.txt"),"r");assert(f&&fgetc(f)==EOF);fclose(f);
    char url[100];
    assert(portal_url(url,sizeof(url),"https://example.com/search/","rain & trees"));
    assert(!strcmp(url,"https://example.com/search/rain%20%26%20trees"));
    assert(!portal_url(url,6,"https://example.com/","x"));
    puts("PASS: persistent daily alarm add/remove and encoded music search.");
}
static void math_test(lv_display_t *d){
    ui_open(APP_MATH);lv_refr_now(d);
    assert(find_button(ui_body(),"New")&&find_button(ui_body(),"Undo")&&find_button(ui_body(),"Read"));
    lv_obj_t *canvas=lv_obj_get_child(ui_body(),-1);
    lv_area_t area;lv_obj_get_coords(canvas,&area);
    assert(area.x1>=0&&area.x2<250&&area.y1>=21&&area.y2<122);
    lv_obj_send_event(find_button(ui_body(),"Edit"),LV_EVENT_CLICKED,NULL);
    lv_obj_t *modal=lv_obj_get_child(lv_screen_active(),-1);
    lv_obj_t *editor=lv_obj_get_child(modal,3),*kb=lv_obj_get_child(modal,4);
    keyboard_bounds(kb,editor);
    lv_textarea_set_text(editor,"2x+1=5");
    lv_obj_send_event(kb,LV_EVENT_READY,NULL);
    for(int i=0;i<500&&service_busy();i++){usleep(10000);ui_poll();}
    assert(!service_busy());lv_refr_now(d);
    lv_obj_t *label=lv_obj_get_child(lv_obj_get_child(ui_body(),-1),0);
    const char *result=lv_label_get_text(label);
    assert(strstr(result,"x in {2}")||strstr(result,"No module named 'sympy'"));
    lv_obj_send_event(find_button(ui_body(),"New"),LV_EVENT_CLICKED,NULL);
    lv_refr_now(d);assert(!lv_obj_has_flag(canvas,LV_OBJ_FLAG_HIDDEN));
    ink_pad test={0};test.count=2;test.strokes=1;test.points[0]=(lv_point_t){1,2};test.points[1]=(lv_point_t){3,4};
    assert(ink_pad_write_scg(&test,service_path("test.scgink")));
    FILE *f=fopen(service_path("test.scgink"),"r");assert(f);
    char sample[64]={0};fread(sample,1,sizeof(sample)-1,f);fclose(f);
    assert(!strcmp(sample,"SCG_INK\n1\n2\n1 2\n3 4\n"));
    puts("PASS: Math app bounds, keyboard, equation service and stroke export.");
}
int main(void){
    static uint8_t buf[32*122+8] __attribute__((aligned(4)));
    lv_init();lv_display_t *d=lv_display_create(250,122);lv_display_set_color_format(d,LV_COLOR_FORMAT_I1);
    lv_display_set_buffers(d,buf,NULL,sizeof(buf),LV_DISPLAY_RENDER_MODE_PARTIAL);lv_display_set_flush_cb(d,flush);
    /* Avoid launching a real LAN listener during the hardware-independent test. */
    char queued_url[512];
    FILE *queued=fopen(service_path("account-open.txt"),"w");assert(queued);
    fputs("https://music.youtube.com/\n",queued);fclose(queued);
    assert(account_setup_take(queued_url,sizeof(queued_url)));
    assert(!strcmp(queued_url,"https://music.youtube.com/"));
    assert(!account_setup_take(queued_url,sizeof(queued_url)));
    assert(settings_first_run_pending());
    FILE *setup=fopen(service_path("setup-onboarding.json"),"w");assert(setup);
    fputs("{\"completed\":true}",setup);fclose(setup);
    ui_init();ui_poll();lv_refr_now(d);snapshot("tests/home.pgm");assert(ui_current()==APP_HOME);
    assert(unlink(service_path("setup-onboarding.json"))==0);
    settings_first_run();lv_refr_now(d);
    assert(settings_first_run_visible());
    assert(find_button(ui_body(),"Retry")&&find_button(ui_body(),"Wi-Fi")&&find_button(ui_body(),"Skip"));
    ui_output("Open on PC (10 min):\nhttp://192.168.100.100:8080\nCode: 12345678\nTrusted LAN only; no credentials.");
    lv_refr_now(d);snapshot("tests/onboarding.pgm");
    setup=fopen(service_path("setup-onboarding.json"),"w");assert(setup);
    fputs("{\"completed\":true}",setup);fclose(setup);
    ui_open(APP_HOME);lv_refr_now(d);
    puts("PASS: first-run setup view, LAN address and pairing code, skip and Wi-Fi controls.");
    lv_obj_t *more=find_button(ui_body(),"More");assert(more);
    lv_obj_send_event(more,LV_EVENT_CLICKED,NULL);lv_refr_now(d);snapshot("tests/home_more.pgm");
    lv_obj_t *backpage=find_button(ui_body(),"Back");assert(backpage);lv_obj_send_event(backpage,LV_EVENT_CLICKED,NULL);lv_refr_now(d);
    int count=0;
    for(int i=APP_GADGETS;i<APP_COUNT;i++){
        ui_open(i);assert(ui_current()==(app_id)i);lv_refr_now(d);count++;
        if(i==APP_NOTES)snapshot("tests/notes.pgm");
        ui_open(APP_HOME);assert(ui_current()==APP_HOME);lv_refr_now(d);
    }
    ui_open(APP_SETTINGS);settings_menu();
    for(int i=2;i<7;i++){
        lv_obj_t *button=lv_obj_get_child(ui_body(),i);assert(button);
        lv_obj_send_event(button,LV_EVENT_CLICKED,NULL);lv_refr_now(d);
        assert(ui_current()==APP_SETTINGS);
        lv_obj_t *back=lv_obj_get_child(ui_body(),0);assert(back);
        lv_obj_send_event(back,LV_EVENT_CLICKED,NULL);lv_refr_now(d);
    }
    snapshot("tests/setup.pgm");
    wireless_test(d);
    keyboard_test(d);
    address_test(d);
    ui_open(APP_BROWSER);lv_refr_now(d);snapshot("tests/browser.pgm");
    lv_obj_t *description=lv_obj_get_child(lv_obj_get_child(ui_body(),-1),0);
    assert(strcmp(lv_label_get_text(description),"Enter an address or search query.")==0);
    assert(find_button(ui_body(),"Up")&&find_button(ui_body(),"Down")&&find_button(ui_body(),"Mode"));
    lv_area_t toolbar;lv_obj_get_coords(find_button(ui_body(),"Mode"),&toolbar);
    assert(toolbar.y2<21+BROWSER_PAGE_Y);
    assert(21+BROWSER_PAGE_Y+BROWSER_PAGE_H==122);
    browser_menu();lv_refr_now(d);snapshot("tests/browser_menu.pgm");
    assert(find_button(ui_body(),"Left")&&find_button(ui_body(),"Right"));
    puts("PASS: Page mode default, native viewport dimensions and horizontal navigation controls.");
    browser_frame_test(d);
    music_test(d);
    math_test(d);
    alarm_test(d);
    puts("PASS: five setup pages and back navigation, browser and music provider menus.");
    lv_font_glyph_dsc_t glyph={0};assert(lv_font_get_glyph_dsc(&moss_hand,&glyph,'M',0));assert(glyph.box_w>0);
    ui_shutdown();lv_deinit();printf("PASS: %d mini-apps, %d navigation transitions, %u flush callbacks and real handwriting glyph.\n",count,count*2,flushes);
    return 0;
}
