#ifndef MOSS_WEB_PORTAL_H
#define MOSS_WEB_PORTAL_H
#include <stdbool.h>
#include <stddef.h>
/* Percent-encode an untrusted query as a single URL component. */
bool portal_url(char *out,size_t capacity,const char *prefix,const char *value);
#endif
