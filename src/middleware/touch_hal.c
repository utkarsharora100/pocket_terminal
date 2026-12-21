#include "touch_hal.h"
#include "GT1151.h"
#include "DEV_Config.h"
extern GT1151_Dev Dev_Now;
static lv_point_t last;
static bool pressed;
void touch_hal_init(void){pressed=false;last=(lv_point_t){0,0};}
void touch_hal_read(lv_indev_t *indev,lv_indev_data_t *data){
    (void)indev;
    /* Poll GT1151 status rather than racing an IRQ thread or treating absent frames as release. */
    Dev_Now.Touch=1;
    if(GT_Scan()==0){
        pressed=Dev_Now.TouchCount>0;
        if(pressed){
            int x=Dev_Now.Y[0],y=121-Dev_Now.X[0];
            last.x=x<0?0:(x>249?249:x);last.y=y<0?0:(y>121?121:y);
        }
    }
    data->point=last;data->state=pressed?LV_INDEV_STATE_PRESSED:LV_INDEV_STATE_RELEASED;
}
lv_indev_t *touch_hal_create_indev(void){
    lv_indev_t *indev=lv_indev_create();lv_indev_set_type(indev,LV_INDEV_TYPE_POINTER);lv_indev_set_read_cb(indev,touch_hal_read);return indev;
}
