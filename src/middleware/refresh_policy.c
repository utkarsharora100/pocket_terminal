#include "refresh_policy.h"

void epd_refresh_changed(epd_refresh_policy *p, uint64_t now){
    if(!p->pending)p->first_change=now;
    p->last_change=now;
    p->pending=true;
}

uint64_t epd_refresh_deadline(const epd_refresh_policy *p){
    uint64_t quiet=p->last_change+EPD_SETTLE_MS;
    uint64_t maximum=p->first_change+EPD_MAX_BATCH_MS;
    uint64_t due=quiet<maximum?quiet:maximum;
    return due>p->ready_after?due:p->ready_after;
}

bool epd_refresh_full(const epd_refresh_policy *p){
    return !p->displayed||p->partials>=EPD_FULL_REFRESH_INTERVAL-1u;
}

void epd_refresh_completed(epd_refresh_policy *p, bool full, uint64_t now){
    p->displayed=true;
    p->partials=full?0:p->partials+1;
    p->ready_after=now+EPD_MIN_GAP_MS;
}
