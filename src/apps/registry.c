#include "ui.h"
#include "assets.h"
#include "apps.h"
const app_entry moss_apps[]={
    {APP_RADIO,"Radio",&moss_radio,radio_open,radio_menu},
    {APP_GADGETS,"Devices",&moss_gadgets,gadgets_open,gadgets_menu},
    {APP_TERMINAL,"Terminal",&moss_terminal,terminal_app_open,terminal_app_menu},
    {APP_SETTINGS,"Settings",&moss_sprite,settings_open,settings_menu},
    {APP_COUNT,NULL,NULL,NULL,NULL}
};
