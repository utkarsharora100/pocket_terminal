#ifndef MOSS_SERVICE_H
#define MOSS_SERVICE_H
#include <stdbool.h>
#include <stddef.h>
typedef void (*service_done)(bool ok,const char *output);
bool service_start(service_done done,const char *action,const char *a,const char *b,const char *c);
void service_poll(void);
void service_cancel(void);
bool service_busy(void);
const char *service_path(const char *name);
#endif
