#include "EPD_2in13_V4.h"
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

int EPD_RST_PIN=1,EPD_DC_PIN=2,EPD_CS_PIN=3,EPD_BUSY_PIN=4;
static bool data_mode;
static unsigned resets,activations,writes,sleeps;
static uint8_t command,planes[3],first_bytes[3],waveforms[2];
static uint8_t frame[4000];
void DEV_Digital_Write(UWORD pin,UBYTE value){
    if(pin==EPD_DC_PIN)data_mode=value;
    if(pin==EPD_RST_PIN&&!value)resets++;
}
UBYTE DEV_Digital_Read(UWORD pin){assert(pin==EPD_BUSY_PIN);return 0;}
void DEV_Delay_ms(UDOUBLE ms){(void)ms;}
void DEV_SPI_WriteByte(UBYTE value){
    if(!data_mode){
        command=value;
        if(command==0x20)activations++;
        if(command==0x10)sleeps++;
    }else if(command==0x22){
        assert(activations<2);
        waveforms[activations]=value;
    }
}
void DEV_SPI_Write_nByte(uint8_t *bytes,uint32_t len){
    assert(data_mode&&len==sizeof(frame)&&writes<3);
    planes[writes]=command;first_bytes[writes]=bytes[0];writes++;
}
static void reset_counts(void){
    resets=activations=writes=sleeps=0;
    memset(planes,0,sizeof(planes));memset(waveforms,0,sizeof(waveforms));
}
int main(void){
    memset(frame,0x55,sizeof(frame));
    EPD_2in13_V4_Refresh(frame,0);
    assert(resets==2&&activations==1&&writes==1&&sleeps==1);
    assert(planes[0]==0x24&&first_bytes[0]==0x55&&waveforms[0]==0xff);
    assert(!EPD_2in13_V4_Failed());
    reset_counts();
    EPD_2in13_V4_Refresh(frame,1);
    assert(resets==3&&activations==2&&writes==3&&sleeps==1);
    assert(planes[0]==0x24&&planes[1]==0x26&&planes[2]==0x24);
    assert(first_bytes[0]==0x55&&first_bytes[1]==0x55&&first_bytes[2]==0x55);
    assert(waveforms[0]==0xf7&&waveforms[1]==0xff);
    puts("PASS: original partial-only and full-base-plus-partial panel sequences, waveform, RAM planes and sleep.");
}
