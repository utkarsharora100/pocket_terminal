#include "service.h"
#include "process.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
static bool completed,ok;
static void done(bool success,const char *text){completed=true;ok=success;assert(strstr(text,"Saved"));}
int main(void){
    assert(service_start(done,"note-save","Core subprocess test",NULL,NULL));
    for(int i=0;i<300&&!completed;i++){service_poll();usleep(10000);}
    assert(completed&&ok&&!service_busy());
    assert(terminal_open());terminal_send("printf 'MOSS_%s\\n' PTY_OK\n");
    for(int i=0;i<300;i++){terminal_poll();if(strstr(terminal_text(),"MOSS_PTY_OK\n"))break;usleep(10000);}
    assert(strstr(terminal_text(),"MOSS_PTY_OK\n"));terminal_close();
    puts("PASS: asynchronous service execution and real PTY shell output.");return 0;
}
