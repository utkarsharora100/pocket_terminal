#include "ui.h"
#include "assets.h"
#include "apps.h"
const app_entry moss_apps[]={
    {APP_GADGETS,"Gadgets",&moss_gadgets,gadgets_open,gadgets_menu},
    {APP_MUSIC,"Music",&moss_music,music_open,music_menu},
    {APP_CHAT,"AI Chat",&moss_chat,chat_open,chat_menu},
    {APP_NOTES,"Notes",&moss_notes,notes_open,notes_menu},
    {APP_BROWSER,"Browser",&moss_browser,browser_open,browser_menu},
    {APP_TERMINAL,"Terminal",&moss_terminal,terminal_app_open,terminal_app_menu},
    {APP_MATH,"Math",&moss_math,math_open,math_menu},
    {APP_SETTINGS,"Settings",&moss_sprite,settings_open,settings_menu},
    {APP_COUNT,NULL,NULL,NULL,NULL}
};
