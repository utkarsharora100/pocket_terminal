#ifndef MOSS_REFRESH_POLICY_H
#define MOSS_REFRESH_POLICY_H
#include <stdbool.h>
#include <stdint.h>

/* Timing is in monotonic milliseconds, not LVGL flush counts. */
#define EPD_SETTLE_MS 100u
#define EPD_MAX_BATCH_MS 300u
#define EPD_MIN_GAP_MS 200u
#define EPD_PARTIAL_LIMIT 10u

typedef struct {
    uint64_t first_change, last_change, ready_after;
    unsigned partials;
    bool pending, displayed;
} epd_refresh_policy;

void epd_refresh_changed(epd_refresh_policy *p, uint64_t now);
uint64_t epd_refresh_deadline(const epd_refresh_policy *p);
bool epd_refresh_full(const epd_refresh_policy *p);
void epd_refresh_completed(epd_refresh_policy *p, bool full, uint64_t now);
#endif
