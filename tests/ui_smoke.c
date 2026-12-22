#include "lvgl/lvgl.h"
#include "ui.h"
#include "assets.h"
#include "apps.h"
#include "network_settings.h"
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
    ui_open(APP_TERMINAL);
    ui_prompt("Command","echo hello",false,capture);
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
    assert(found&&strcmp(lv_textarea_get_text(editor),"echo helloq")==0);
    lv_obj_send_event(kb,LV_EVENT_READY,NULL);
    assert(strcmp(submitted,"echo helloq")==0);
    ui_prompt("Password","secret",true,capture);
    modal=lv_obj_get_child(lv_screen_active(),-1);
    editor=lv_obj_get_child(modal,3);kb=lv_obj_get_child(modal,4);
    assert(lv_textarea_get_password_mode(editor));keyboard_bounds(kb,editor);
    lv_obj_send_event(kb,LV_EVENT_CANCEL,NULL);
    assert(strcmp(submitted,"echo helloq")==0);
    puts("PASS: all four keyboard layouts and key bounds, text entry, submit, password and cancel.");
}


static lv_obj_t *find_button(lv_obj_t *root,const char *text){
    if(lv_obj_check_type(root,&lv_button_class)){
        for(uint32_t j=0;j<lv_obj_get_child_count(root);j++){
            lv_obj_t *label=lv_obj_get_child(root,j);
            if(label&&lv_obj_check_type(label,&lv_label_class)&&!strcmp(lv_label_get_text(label),text))return root;
        }
    }
    for(uint32_t i=0;i<lv_obj_get_child_count(root);i++){
        lv_obj_t *button=find_button(lv_obj_get_child(root,i),text);
        if(button)return button;
    }
    return NULL;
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
int main(void){
    static uint8_t buf[32*122+8] __attribute__((aligned(4)));
    lv_init();lv_display_t *d=lv_display_create(250,122);lv_display_set_color_format(d,LV_COLOR_FORMAT_I1);
    lv_display_set_buffers(d,buf,NULL,sizeof(buf),LV_DISPLAY_RENDER_MODE_PARTIAL);lv_display_set_flush_cb(d,flush);
    ui_init();ui_poll();lv_refr_now(d);assert(ui_current()==APP_HOME);
    assert(lv_obj_get_child_count(ui_body())==4);snapshot("tests/home.pgm");
    for(int i=APP_RADIO;i<APP_COUNT;i++){
        ui_open(i);assert(ui_current()==(app_id)i);lv_refr_now(d);
        if(i==APP_RADIO){
            assert(find_button(ui_body(),"Adapter")&&find_button(ui_body(),"Capture")&&find_button(ui_body(),"Archive")&&find_button(ui_body(),"Tools"));
            const char *sections[]={"Adapter","Capture","Archive","Tools","Wi-Fi audit","BT audit"};
            const lv_image_dsc_t *art[]={&moss_radio,&moss_capture,&moss_archive,&moss_toolkit,&moss_wifi_audit,&moss_bluetooth_audit};
            for(int j=0;j<6;j++){
                lv_obj_t *tile=find_button(ui_body(),sections[j]);
                assert(lv_obj_get_style_border_width(tile,0)==0);
                assert(lv_image_get_src(lv_obj_get_child(tile,1))==art[j]);
                assert(art[j]->header.w==40&&art[j]->header.h==28);
            }
            snapshot("tests/radio_home.pgm");
            lv_obj_send_event(find_button(ui_body(),"Wi-Fi audit"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
            assert(find_button(ui_body(),"Save baseline")&&find_button(ui_body(),"Frame counts"));
            snapshot("tests/wifi_audit.pgm");
            lv_obj_send_event(find_button(ui_body(),"<"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
            lv_obj_send_event(find_button(ui_body(),"BT audit"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
            assert(find_button(ui_body(),"GATT flags")&&find_button(ui_body(),"HCI (8s)"));
            snapshot("tests/bluetooth_audit.pgm");
            lv_obj_send_event(find_button(ui_body(),"<"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
            lv_obj_send_event(find_button(ui_body(),"Capture"),LV_EVENT_CLICKED,NULL);
            lv_refr_now(d);snapshot("tests/radio_after_click.pgm");
            assert(find_button(ui_body(),"Configure")&&find_button(ui_body(),"Start")&&find_button(ui_body(),"Stop"));
            lv_obj_send_event(find_button(ui_body(),"Configure"),LV_EVENT_CLICKED,NULL);
            lv_refr_now(d);snapshot("tests/radio_config.pgm");
            assert(find_button(ui_body(),"Pick adapter")&&find_button(ui_body(),"Lab BSSID")&&find_button(ui_body(),"PCAP"));
            lv_area_t a;lv_obj_get_coords(find_button(ui_body(),"PCAP"),&a);assert(a.y2<122);
            lv_obj_send_event(find_button(ui_body(),"<"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
            lv_obj_send_event(find_button(ui_body(),"Start"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
            assert(find_button(ui_body(),"Confirm")&&find_button(ui_body(),"Cancel"));
            assert(!service_busy());
            lv_obj_send_event(find_button(ui_body(),"Cancel"),LV_EVENT_CLICKED,NULL);lv_refr_now(d);
            assert(find_button(ui_body(),"Start"));
        }
        ui_open(APP_HOME);lv_refr_now(d);
    }
    wireless_test(d);keyboard_test(d);
    lv_font_glyph_dsc_t glyph={0};assert(lv_font_get_glyph_dsc(&moss_hand,&glyph,'T',0));assert(glyph.box_w>0);
    ui_shutdown();lv_deinit();printf("PASS: four apps, keyboard and %u flush callbacks.\n",flushes);
    return 0;
}
