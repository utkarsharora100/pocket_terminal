#include "refresh_policy.h"
#include <assert.h>
#include <stdio.h>

int main(void){
    epd_refresh_policy p={0};
    assert(epd_refresh_full(&p));
    epd_refresh_changed(&p,1000);
    assert(epd_refresh_deadline(&p)==1100);
    epd_refresh_changed(&p,1050);
    assert(epd_refresh_deadline(&p)==1150);
    epd_refresh_changed(&p,1280);
    assert(epd_refresh_deadline(&p)==1300); /* continuous input cannot starve */
    p.pending=false;
    epd_refresh_completed(&p,true,2000);
    assert(!epd_refresh_full(&p));
    epd_refresh_changed(&p,2010);
    assert(epd_refresh_deadline(&p)==2200); /* after physical completion */
    p.pending=false;
    for(unsigned i=0;i<EPD_FULL_REFRESH_INTERVAL-1u;i++){
        assert(!epd_refresh_full(&p));
        epd_refresh_completed(&p,false,2500+i*1000);
    }
    assert(p.partials==EPD_FULL_REFRESH_INTERVAL-1u);
    assert(epd_refresh_full(&p));
    epd_refresh_completed(&p,true,150000);
    assert(p.partials==0&&!epd_refresh_full(&p));
    puts("PASS: e-paper debounce, batching, cooldown and original 100-frame full-refresh cadence.");
}
