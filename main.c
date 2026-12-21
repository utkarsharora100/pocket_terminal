#include <unistd.h>

#include "lvgl/lvgl.h"
#include "src/middleware/epd_hal.h"
#include "src/middleware/tick_hal.h"
#include "src/middleware/touch_hal.h"
#include "src/ui/ui.h"

int main(void)
{
    lv_init();
    lv_tick_set_cb(tick_hal_get_ms);

    touch_hal_init();
    epd_hal_init();
    epd_hal_create_display();
    touch_hal_create_indev();

    ui_init();

    while (1) {
        lv_timer_handler();
        usleep(5000);
    }
}
