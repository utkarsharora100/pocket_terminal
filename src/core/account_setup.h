#ifndef MOSS_ACCOUNT_SETUP_H
#define MOSS_ACCOUNT_SETUP_H
#include <stdbool.h>
#include <stddef.h>
/* Consume a single locally queued provider link. */
bool account_setup_take(char *url,size_t capacity);
#endif
