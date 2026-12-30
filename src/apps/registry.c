#include "ui.h"
#include "apps.h"
#include "solomon.h"
#include "solomon_art.h"
const app_entry moss_apps[]={
    {APP_HOME,"SOLOMON",&sol_workshop,solomon_home,solomon_menu},
    {APP_GADGETS,"Script rack",&sol_tape,solomon_rack,solomon_menu},
    {APP_TERMINAL,"Terminal",&sol_terminal,terminal_app_open,terminal_app_menu},
    {APP_SETTINGS,"Radio room",&sol_radio,solomon_network,solomon_menu},
    {APP_COUNT,NULL,NULL,NULL,NULL}
};
