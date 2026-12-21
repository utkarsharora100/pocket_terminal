#ifndef MOSS_PROCESS_H
#define MOSS_PROCESS_H
#include <stdbool.h>
bool terminal_open(void);
void terminal_send(const char *text);
bool terminal_poll(void);
const char *terminal_text(void);
void terminal_close(void);
bool player_play(const char *path);
bool player_pause(void);
void player_stop(void);
bool player_active(void);
#endif
