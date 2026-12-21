#include <signal.h>
#include <stdio.h>
#include <unistd.h>
#include "lvgl/lvgl.h"
#include "src/middleware/epd_hal.h"
#include "src/middleware/tick_hal.h"
#include "src/middleware/touch_hal.h"
#include "src/ui/ui.h"
static volatile sig_atomic_t stop;
static void stop_signal(int sig){(void)sig;stop=1;}
int main(void){
    signal(SIGINT,stop_signal);signal(SIGTERM,stop_signal);
    lv_init();lv_tick_set_cb(tick_hal_get_ms);touch_hal_init();
    if(!epd_hal_init()){fprintf(stderr,"Hardware initialization failed. Check SPI, I2C and GPIO permissions.\n");lv_deinit();return 1;}
    if(!epd_hal_create_display()){epd_hal_shutdown();lv_deinit();return 1;}
    touch_hal_create_indev();ui_init();
    while(!stop&&!epd_hal_failed()){
        ui_poll();uint32_t delay=lv_timer_handler();if(delay>15)delay=15;if(delay<1)delay=1;usleep(delay*1000);
    }
    bool error=epd_hal_failed();ui_shutdown();epd_hal_shutdown();lv_deinit();return error?1:0;
}
