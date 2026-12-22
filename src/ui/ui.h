#ifndef MOSS_UI_H
#define MOSS_UI_H
#include "lvgl/lvgl.h"
#include "service.h"
typedef enum {APP_HOME,APP_RADIO,APP_GADGETS,APP_TERMINAL,APP_SETTINGS,APP_COUNT} app_id;
typedef struct {app_id id;const char *name;const lv_image_dsc_t *icon;void (*open)(void);void (*menu)(void);} app_entry;
typedef void (*text_done)(const char *);
typedef const char *(*text_suggest)(const char *);
void ui_init(void);
void ui_poll(void);
void ui_shutdown(void);
void ui_open(app_id id);
app_id ui_current(void);
lv_obj_t *ui_body(void);
lv_obj_t *ui_label(lv_obj_t *parent,const char *text,int x,int y,int w,int h);
lv_obj_t *ui_button(lv_obj_t *parent,const char *text,int x,int y,int w,int h,lv_event_cb_t cb,void *data);
lv_obj_t *ui_icon_tile(lv_obj_t *parent,const char *name,const lv_image_dsc_t *image,int x,int y,int w,int h,lv_event_cb_t cb,void *data);
void ui_output(const char *text);
void ui_output_clear(void);
lv_obj_t *ui_output_image(const char *text,const lv_image_dsc_t *image);
void ui_status(const char *text);
void ui_prompt(const char *title,const char *initial,bool password,text_done done);
void ui_prompt_suggest(const char *title,const char *initial,text_done done,text_suggest suggest);
void ui_request(const char *action,const char *a,const char *b,const char *c);
void ui_request_cb(service_done done,const char *action,const char *a,const char *b,const char *c);
void ui_menu_close(void);
void ui_set_theme(const char *theme);
const char *ui_theme(void);
extern const app_entry moss_apps[];
#endif
