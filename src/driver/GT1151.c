#include "GT1151.h"

GT1151_Dev Dev_Now, Dev_Old;
UBYTE GT_Gesture_Mode = 0;

void GT_Reset(void)
{
	TRST_1;
	DEV_Delay_ms(100);
	TRST_0;
	DEV_Delay_ms(100);
	TRST_1;
	DEV_Delay_ms(100);
}

void GT_Write(UWORD Reg, char *Data, UBYTE len)
{
	I2C_Write_Byte(Reg, Data, len);
}

void GT_Read(UWORD Reg, char *Data, UBYTE len)
{
	I2C_Read_Byte(Reg, Data, len);
}

void GT_ReadVersion(void)
{
	char buf[4]={0};
	GT_Read(0x8140, buf, 4);
	printf("Product ID is %c %c %c %c \r\n", buf[0], buf[1], buf[2] ,buf[3]);
}

void GT_Init(void)
{
	GT_Reset();
	GT_ReadVersion();
}

void GT_Gesture(void)
{
	char buf[3] ={0x08, 0x00, 0xf8};
	GT_Write(0x8040, &buf[0], 1);
	GT_Write(0x8041, &buf[1], 1);
	GT_Write(0x8042, &buf[2], 1);
	GT_Gesture_Mode = 1;
	printf("into gesture mode \r\n");
	DEV_Delay_ms(1);
}

void GT_Gesture_Scan(void)
{
	char buf;
	GT_Read(0x814c, &buf, 1);
	if(buf == 0xcc)
	{
		printf("gesture mode exiting \r\n");
		GT_Gesture_Mode = 0;
		GT_Reset();
		Dev_Old.X[0] = Dev_Now.X[0];
		Dev_Old.Y[0] = Dev_Now.Y[0];
		Dev_Old.S[0] = Dev_Now.S[0];
	}
	else
	{
		buf = 0x00;
		GT_Write(0x814c, &buf, 1);
	}
		
}

UBYTE GT_Scan(void)
{
    uint8_t status=0, data[CT_MAX_TOUCH*8]={0};char clear=0;
    if(I2C_Read_Byte(0x814E,(char*)&status,1)!=0)return 1;
    if(!(status&0x80))return 1; /* no new sample */
    uint8_t n=status&0x0f;
    if(n>CT_MAX_TOUCH){I2C_Write_Byte(0x814E,&clear,1);return 1;}
    if(n&&I2C_Read_Byte(0x814F,(char*)data,n*8)!=0)return 1;
    if(I2C_Write_Byte(0x814E,&clear,1)!=0)return 1;
    Dev_Now.TouchCount=n;Dev_Now.TouchpointFlag=1;
    for(unsigned i=0;i<n;i++){
        unsigned o=i*8;Dev_Now.Touchkeytrackid[i]=data[o];
        Dev_Now.X[i]=(uint16_t)(data[o+1]|data[o+2]<<8);
        Dev_Now.Y[i]=(uint16_t)(data[o+3]|data[o+4]<<8);
        Dev_Now.S[i]=(uint16_t)(data[o+5]|data[o+6]<<8);
    }
    return 0;
}
