#include "lvgl/lvgl.h"
#include "ui.h"
#include "assets.h"
#include "apps.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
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
int main(void){
    static uint8_t buf[32*122+8] __attribute__((aligned(4)));
    lv_init();lv_display_t *d=lv_display_create(250,122);lv_display_set_color_format(d,LV_COLOR_FORMAT_I1);
    lv_display_set_buffers(d,buf,NULL,sizeof(buf),LV_DISPLAY_RENDER_MODE_PARTIAL);lv_display_set_flush_cb(d,flush);
    ui_init();ui_poll();lv_refr_now(d);snapshot("tests/home.pgm");assert(ui_current()==APP_HOME);
    int count=0;
    for(int i=APP_GADGETS;i<APP_COUNT;i++){
        ui_open(i);assert(ui_current()==(app_id)i);lv_refr_now(d);count++;
        if(i==APP_NOTES)snapshot("tests/notes.pgm");
        ui_open(APP_HOME);assert(ui_current()==APP_HOME);lv_refr_now(d);
    }
    ui_open(APP_SETTINGS);settings_menu();
    for(int i=0;i<5;i++){
        lv_obj_t *button=lv_obj_get_child(ui_body(),i);assert(button);
        lv_obj_send_event(button,LV_EVENT_CLICKED,NULL);lv_refr_now(d);
        assert(ui_current()==APP_SETTINGS);
        lv_obj_t *back=lv_obj_get_child(ui_body(),0);assert(back);
        lv_obj_send_event(back,LV_EVENT_CLICKED,NULL);lv_refr_now(d);
    }
    snapshot("tests/setup.pgm");
    ui_open(APP_BROWSER);browser_menu();lv_refr_now(d);
    ui_open(APP_MUSIC);music_menu();lv_refr_now(d);
    puts("PASS: five setup pages and back navigation, browser and music provider menus.");
    lv_font_glyph_dsc_t glyph={0};assert(lv_font_get_glyph_dsc(&moss_hand,&glyph,'M',0));assert(glyph.box_w>0);
    ui_shutdown();lv_deinit();printf("PASS: %d mini-apps, %d navigation transitions, %u flush callbacks and real handwriting glyph.\n",count,count*2,flushes);
    return 0;
}
