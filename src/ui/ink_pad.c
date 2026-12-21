#include "ink_pad.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void point(ink_pad *pad,int x,int y){
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)
        if(x+i>=0&&x+i<INK_W&&y+j>=0&&y+j<INK_H)
            pad->pixels[(y+j)*INK_W+x+i]=0;
}
static void line(ink_pad *pad,lv_point_t a,lv_point_t b){
    int x=a.x,y=a.y,dx=abs(b.x-x),dy=-abs(b.y-y);
    int sx=x<b.x?1:-1,sy=y<b.y?1:-1,err=dx+dy;
    for(;;){point(pad,x,y);if(x==b.x&&y==b.y)break;
        int e=2*err;if(e>=dy){err+=dy;x+=sx;}if(e<=dx){err+=dx;y+=sy;}}
}
static void draw(lv_event_t *event){
    ink_pad *pad=lv_event_get_user_data(event);
    lv_event_code_t code=lv_event_get_code(event);
    if(code==LV_EVENT_RELEASED||code==LV_EVENT_PRESS_LOST){pad->active=false;return;}
    lv_indev_t *input=lv_indev_active();if(!input)return;
    lv_point_t p;lv_indev_get_point(input,&p);
    lv_area_t area;lv_obj_get_coords(pad->canvas,&area);
    p.x-=area.x1;p.y-=area.y1;
    if(p.x<0||p.x>=INK_W||p.y<0||p.y>=INK_H){pad->active=false;return;}
    if(pad->count==INK_POINTS)return;
    if(!pad->active){
        if(pad->strokes==INK_STROKES)return;
        pad->starts[pad->strokes++]=pad->count;pad->active=true;point(pad,p.x,p.y);
    }else{
        lv_point_t last=pad->points[pad->count-1];
        if(last.x==p.x&&last.y==p.y)return;
        line(pad,last,p);
    }
    pad->points[pad->count++]=p;lv_obj_invalidate(pad->canvas);
}
void ink_pad_clear(ink_pad *pad){
    memset(pad->pixels,255,sizeof(pad->pixels));
    pad->count=pad->strokes=0;pad->active=false;
    if(pad->canvas)lv_obj_invalidate(pad->canvas);
}
void ink_pad_open(ink_pad *pad,lv_obj_t *parent,int x,int y){
    pad->canvas=NULL;ink_pad_clear(pad);
    pad->canvas=lv_canvas_create(parent);
    lv_canvas_set_buffer(pad->canvas,pad->pixels,INK_W,INK_H,LV_COLOR_FORMAT_RGB565);
    lv_obj_set_pos(pad->canvas,x,y);lv_obj_set_style_border_width(pad->canvas,1,0);
    lv_obj_add_flag(pad->canvas,LV_OBJ_FLAG_CLICKABLE);
    lv_obj_remove_flag(pad->canvas,LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_add_event_cb(pad->canvas,draw,LV_EVENT_PRESSED,pad);
    lv_obj_add_event_cb(pad->canvas,draw,LV_EVENT_PRESSING,pad);
    lv_obj_add_event_cb(pad->canvas,draw,LV_EVENT_RELEASED,pad);
    lv_obj_add_event_cb(pad->canvas,draw,LV_EVENT_PRESS_LOST,pad);
}
void ink_pad_undo(ink_pad *pad){
    if(!pad->strokes)return;
    pad->count=pad->starts[--pad->strokes];pad->active=false;
    memset(pad->pixels,255,sizeof(pad->pixels));
    for(unsigned s=0;s<pad->strokes;s++){
        unsigned start=pad->starts[s],end=s+1<pad->strokes?pad->starts[s+1]:pad->count;
        point(pad,pad->points[start].x,pad->points[start].y);
        for(unsigned i=start+1;i<end;i++)line(pad,pad->points[i-1],pad->points[i]);
    }
    lv_obj_invalidate(pad->canvas);
}
bool ink_pad_write_pgm(const ink_pad *pad,const char *path){
    if(!pad->count)return false;
    FILE *f=fopen(path,"wb");if(!f)return false;
    fprintf(f,"P5\n%d %d\n255\n",INK_W*3,INK_H*3);
    for(int y=0;y<INK_H*3;y++)for(int x=0;x<INK_W*3;x++)
        fputc(pad->pixels[(y/3)*INK_W+x/3]?255:0,f);
    return fclose(f)==0;
}
bool ink_pad_write_scg(const ink_pad *pad,const char *path){
    if(!pad->count||!pad->strokes)return false;
    FILE *f=fopen(path,"w");if(!f)return false;
    fprintf(f,"SCG_INK\n%u\n",pad->strokes);
    for(unsigned s=0;s<pad->strokes;s++){
        unsigned start=pad->starts[s],end=s+1<pad->strokes?pad->starts[s+1]:pad->count;
        fprintf(f,"%u\n",end-start);
        for(unsigned i=start;i<end;i++)fprintf(f,"%d %d\n",(int)pad->points[i].x,(int)pad->points[i].y);
    }
    return fclose(f)==0;
}
