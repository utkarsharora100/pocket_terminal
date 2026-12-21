#ifndef EPD_HAL_H
#define EPD_HAL_H
#include "lvgl/lvgl.h"
#include <stdbool.h>
bool epd_hal_init(void);
lv_display_t *epd_hal_create_display(void);
void epd_hal_flush(lv_display_t *disp,const lv_area_t *area,uint8_t *px_map);
void epd_hal_shutdown(void);
bool epd_hal_failed(void);
#endif
