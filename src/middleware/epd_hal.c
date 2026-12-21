#include "epd_hal.h"
#include "EPD_2in13_V4.h"
#include "DEV_Config.h"
#include "GT1151.h"
#include <pthread.h>
#include <stdatomic.h>
#include <string.h>
#define WIDTH 250
#define HEIGHT 122
#define FRAME_BYTES (16*WIDTH)
#define FULL_INTERVAL 5
static uint8_t stage[FRAME_BYTES],queued[FRAME_BYTES];
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t changed=PTHREAD_COND_INITIALIZER;
static pthread_t thread;
static bool active,pending,stopping;
static atomic_bool failed;
extern int IIC_Address;
static void *refresh_worker(void *arg){
    (void)arg;uint8_t frame[FRAME_BYTES],previous[FRAME_BYTES];memset(previous,255,sizeof(previous));
    int count=FULL_INTERVAL;bool first=true;
    while(1){
        pthread_mutex_lock(&lock);
        while(!pending&&!stopping)pthread_cond_wait(&changed,&lock);
        if(stopping){pthread_mutex_unlock(&lock);break;}
        memcpy(frame,queued,sizeof(frame));pending=false;pthread_mutex_unlock(&lock);
        if(!first&&!memcmp(frame,previous,sizeof(frame)))continue;
        if(count>=FULL_INTERVAL){EPD_2in13_V4_Init(EPD_2IN13_V4_FULL);EPD_2in13_V4_Display_Base(frame);count=0;}
        else {EPD_2in13_V4_Init(EPD_2IN13_V4_PART);EPD_2in13_V4_Display_Partial_Wait(frame);count++;}
        EPD_2in13_V4_Sleep();if(EPD_2in13_V4_Failed()){atomic_store(&failed,true);break;}
        memcpy(previous,frame,sizeof(frame));first=false;
    }
    return NULL;
}
bool epd_hal_init(void){
    IIC_Address=0x14;atomic_store(&failed,false);
    if(DEV_ModuleInit()!=0)return false;
    memset(stage,255,sizeof(stage));GT_Init();
    EPD_2in13_V4_Init(EPD_2IN13_V4_FULL);
    EPD_2in13_V4_Clear();EPD_2in13_V4_Sleep();
    if(EPD_2in13_V4_Failed()){DEV_ModuleExit();return false;}
    pending=false;stopping=false;
    if(pthread_create(&thread,NULL,refresh_worker,NULL)){DEV_ModuleExit();return false;}
    active=true;return true;
}
bool epd_hal_failed(void){return atomic_load(&failed);}
void epd_hal_shutdown(void){
    if(active){pthread_mutex_lock(&lock);stopping=true;pthread_cond_signal(&changed);pthread_mutex_unlock(&lock);pthread_join(thread,NULL);active=false;DEV_ModuleExit();}
}
void epd_hal_flush(lv_display_t *disp,const lv_area_t *area,uint8_t *px_map){
    px_map+=8;int stride=(area->x2-area->x1+8)/8;
    for(int y=area->y1;y<=area->y2;y++)for(int x=area->x1;x<=area->x2;x++){
        if(x<0||x>=WIDTH||y<0||y>=HEIGHT)continue;
        int local=x-area->x1,src=(y-area->y1)*stride+local/8,bit=7-local%8;
        int dest=(WIDTH-1-x)*16+y/8,mask=1<<(7-y%8);
        if(px_map[src]&(1<<bit))stage[dest]|=mask;else stage[dest]&=(uint8_t)~mask;
    }
    if(lv_display_flush_is_last(disp)&&active&&!epd_hal_failed()){
        pthread_mutex_lock(&lock);memcpy(queued,stage,sizeof(stage));pending=true;pthread_cond_signal(&changed);pthread_mutex_unlock(&lock);
    }
    lv_display_flush_ready(disp);
}
lv_display_t *epd_hal_create_display(void){
    static uint8_t draw_buf[32*HEIGHT+8] __attribute__((aligned(4)));
    lv_display_t *disp=lv_display_create(WIDTH,HEIGHT);
    if(!disp)return NULL;
    lv_display_set_color_format(disp,LV_COLOR_FORMAT_I1);
    lv_display_set_buffers(disp,draw_buf,NULL,sizeof(draw_buf),LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(disp,epd_hal_flush);
    return disp;
}
