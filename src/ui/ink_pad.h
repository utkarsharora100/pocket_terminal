#ifndef MOSS_INK_PAD_H
#define MOSS_INK_PAD_H
#include "lvgl/lvgl.h"
#define INK_W 242
#define INK_H 68
#define INK_POINTS 4096
#define INK_STROKES 64
typedef struct {
    uint16_t pixels[INK_W*INK_H];
    lv_point_t points[INK_POINTS];
    unsigned starts[INK_STROKES];
    unsigned count, strokes;
    bool active;
    lv_obj_t *canvas;
} ink_pad;
void ink_pad_open(ink_pad *pad,lv_obj_t *parent,int x,int y);
void ink_pad_clear(ink_pad *pad);
void ink_pad_undo(ink_pad *pad);
bool ink_pad_write_pgm(const ink_pad *pad,const char *path);
bool ink_pad_write_scg(const ink_pad *pad,const char *path);
#endif
