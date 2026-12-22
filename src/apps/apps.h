#ifndef MOSS_APPS_H
#define MOSS_APPS_H
#include <stdbool.h>
void gadgets_open(void);void gadgets_menu(void);
void music_open(void);void music_menu(void);
void chat_open(void);void chat_menu(void);
void notes_open(void);void notes_menu(void);
void browser_open_url(const char *url);void browser_open(void);void browser_menu(void);
void terminal_app_open(void);void terminal_app_menu(void);
void math_open(void);void math_menu(void);
void settings_open(void);void settings_menu(void);
bool settings_first_run_pending(void);
bool settings_first_run_visible(void);
void settings_first_run(void);
void weather_open(void);void calendar_open(void);void alarm_open(void);void reminders_open(void);void email_open(void);void news_open(void);
void alarm_poll(void);void alarm_shutdown(void);
#endif
