#include "ui.h"

#include <stdio.h>
#include <sys/utsname.h>

#include "lvgl/lvgl.h"

enum {
    SCREEN_WIDTH = 250,
    SCREEN_HEIGHT = 122,
    HEADER_HEIGHT = 26,
    MARGIN = 6
};

static lv_obj_t *home_screen;
static lv_obj_t *system_screen;
static lv_obj_t *display_screen;

static lv_obj_t *make_label(lv_obj_t *parent, const char *text,
                           const lv_font_t *font, int x, int y,
                           int width, int height, lv_color_t color)
{
    lv_obj_t *label = lv_label_create(parent);
    lv_obj_remove_style_all(label);
    lv_obj_set_style_text_font(label, font, 0);
    lv_obj_set_style_text_color(label, color, 0);
    lv_obj_set_pos(label, x, y);
    lv_obj_set_size(label, width, height);
    lv_label_set_long_mode(label, LV_LABEL_LONG_MODE_DOTS);
    lv_label_set_text(label, text);
    return label;
}

static lv_obj_t *make_screen(const char *title)
{
    lv_obj_t *screen = lv_obj_create(NULL);
    lv_obj_remove_style_all(screen);
    lv_obj_set_size(screen, SCREEN_WIDTH, SCREEN_HEIGHT);
    lv_obj_set_style_bg_color(screen, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(screen, LV_OPA_COVER, 0);
    lv_obj_set_style_pad_all(screen, 0, 0);
    lv_obj_remove_flag(screen, LV_OBJ_FLAG_SCROLLABLE);

    lv_obj_t *header = lv_obj_create(screen);
    lv_obj_remove_style_all(header);
    lv_obj_set_pos(header, 0, 0);
    lv_obj_set_size(header, SCREEN_WIDTH, HEADER_HEIGHT);
    lv_obj_set_style_bg_color(header, lv_color_black(), 0);
    lv_obj_set_style_bg_opa(header, LV_OPA_COVER, 0);
    lv_obj_remove_flag(header, LV_OBJ_FLAG_SCROLLABLE);

    make_label(header, title, &lv_font_montserrat_14,
               MARGIN, 4, SCREEN_WIDTH - 2 * MARGIN, 19,
               lv_color_white());
    return screen;
}

static void navigate(lv_event_t *event)
{
    lv_obj_t *destination = lv_event_get_user_data(event);
    lv_screen_load(destination);
}

static lv_obj_t *make_button(lv_obj_t *parent, int x, int y,
                            int width, int height, lv_obj_t *destination)
{
    lv_obj_t *button = lv_button_create(parent);
    lv_obj_remove_style_all(button);
    lv_obj_set_pos(button, x, y);
    lv_obj_set_size(button, width, height);
    lv_obj_set_style_bg_color(button, lv_color_white(), 0);
    lv_obj_set_style_bg_opa(button, LV_OPA_COVER, 0);
    lv_obj_set_style_border_color(button, lv_color_black(), 0);
    lv_obj_set_style_border_width(button, 1, 0);
    lv_obj_set_style_radius(button, 0, 0);
    lv_obj_set_style_pad_all(button, 0, 0);
    lv_obj_remove_flag(button, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_add_event_cb(button, navigate, LV_EVENT_CLICKED, destination);
    return button;
}

static void add_home_tile(lv_obj_t *destination, int x,
                          const char *title, const char *description)
{
    const int tile_width = 116;
    lv_obj_t *tile = make_button(home_screen, x, 34, tile_width, 80,
                                destination);
    make_label(tile, title, &lv_font_montserrat_14, 8, 18,
               tile_width - 16, 19, lv_color_black());
    make_label(tile, description, &lv_font_unscii_8, 8, 43,
               tile_width - 16, 10, lv_color_black());
}

static void add_back_button(lv_obj_t *screen)
{
    const int width = SCREEN_WIDTH - 2 * MARGIN;
    lv_obj_t *button = make_button(screen, MARGIN, 86, width, 30,
                                  home_screen);
    make_label(button, "Back", &lv_font_montserrat_14,
               8, 5, width - 16, 18, lv_color_black());
}

static void add_info_line(lv_obj_t *screen, const char *text, int y)
{
    make_label(screen, text, &lv_font_unscii_8, MARGIN, y,
               SCREEN_WIDTH - 2 * MARGIN, 12, lv_color_black());
}

void ui_init(void)
{
    char line[160];
    struct utsname info;
    lv_display_t *display = lv_display_get_default();

    home_screen = make_screen("Moss Mayhem");
    system_screen = make_screen("System");
    display_screen = make_screen("Display");

    add_home_tile(system_screen, 6, "System", "Kernel");
    add_home_tile(display_screen, 128, "Display", "Panel");

    if (uname(&info) == 0) {
        snprintf(line, sizeof(line), "OS: %s", info.sysname);
        add_info_line(system_screen, line, 34);
        snprintf(line, sizeof(line), "Kernel: %s", info.release);
        add_info_line(system_screen, line, 50);
        snprintf(line, sizeof(line), "CPU: %s", info.machine);
        add_info_line(system_screen, line, 66);
    } else {
        add_info_line(system_screen, "System information unavailable", 34);
    }
    add_back_button(system_screen);

    snprintf(line, sizeof(line), "Resolution: %ld x %ld",
             (long)lv_display_get_horizontal_resolution(display),
             (long)lv_display_get_vertical_resolution(display));
    add_info_line(display_screen, line, 34);
    add_info_line(display_screen, "E-paper / monochrome", 50);
    snprintf(line, sizeof(line), "LVGL: %d.%d.%d",
             LVGL_VERSION_MAJOR, LVGL_VERSION_MINOR, LVGL_VERSION_PATCH);
    add_info_line(display_screen, line, 66);
    add_back_button(display_screen);

    lv_screen_load(home_screen);
}
