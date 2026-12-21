#include "EPD_2in13_V4.h"
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

int EPD_RST_PIN=1,EPD_DC_PIN=2,EPD_CS_PIN=3,EPD_BUSY_PIN=4;
static bool data_mode;
static unsigned resets,activations,writes;
static uint8_t command,planes[2],first_bytes[2];
static uint8_t previous[4000],next[4000];
void DEV_Digital_Write(UWORD pin,UBYTE value){
    if(pin==EPD_DC_PIN)data_mode=value;
    if(pin==EPD_RST_PIN&&!value)resets++;
}
UBYTE DEV_Digital_Read(UWORD pin){assert(pin==EPD_BUSY_PIN);return 0;}
void DEV_Delay_ms(UDOUBLE ms){(void)ms;}
void DEV_SPI_WriteByte(UBYTE value){
    if(!data_mode){command=value;if(command==0x20)activations++;}
}
void DEV_SPI_Write_nByte(uint8_t *bytes,uint32_t len){
    assert(data_mode&&len==sizeof(previous)&&writes<2);
    planes[writes]=command;first_bytes[writes]=bytes[0];writes++;
}
int main(void){
    memset(previous,0xff,sizeof(previous));memset(next,0x55,sizeof(next));
    EPD_2in13_V4_Init(EPD_2IN13_V4_PART);
    EPD_2in13_V4_Display_Diff(previous,next);
    assert(resets==1&&activations==1&&writes==2);
    assert(planes[0]==0x26&&first_bytes[0]==0xff);
    assert(planes[1]==0x24&&first_bytes[1]==0x55);
    assert(!EPD_2in13_V4_Failed());
    EPD_2in13_V4_Sleep();
    assert(resets==1&&activations==1);
    resets=activations=writes=0;
    EPD_2in13_V4_Init(EPD_2IN13_V4_FULL);
    EPD_2in13_V4_Display_Base(next);
    assert(resets==1&&activations==1&&writes==2);
    assert(planes[0]==0x24&&planes[1]==0x26);
    assert(first_bytes[0]==0x55&&first_bytes[1]==0x55);
    puts("PASS: one reset and activation per update; correct old/new RAM plane writes.");
}
