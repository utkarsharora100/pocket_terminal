#pragma once
#include "lvgl/lvgl.h"
typedef struct {const char *id,*animation;const lv_image_dsc_t *image,*thumb;} sol_art_entry;
const sol_art_entry *sol_art_find(const char *id);
const lv_image_dsc_t *sol_motion_frame(const char *name,unsigned frame);
const lv_image_dsc_t *sol_home_art(unsigned hour);
