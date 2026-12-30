"""Original Solomon one-bit art collection. Regenerate with Pillow, no runtime dependency."""
from pathlib import Path
from PIL import Image, ImageDraw
from math import sin,cos,pi
import hashlib, io, base64, json
from solomon_art import scene,robot,crt,tape,radio,descriptor

ROOT=Path(__file__).resolve().parents[1]
MACHINES="tape radio scope terminal robot disk printer modem fan battery cpu tuner patchbay meter lathe welder camera switch server clock pump solar antenna synth floppy plotter".split()
TOOLS="wrench spool toolbox solder microscope lantern drawer books mug plant cable plug fuse chip diode resistor capacitor badge envelope archive key lock map checklist gear".split()
POSES="wave soldering sleep tea carrying inspect salute run sitting reading typing aerial celebrate sad curious scan charging repair sweep umbrella".split()
PLACES="workshop rooftop mountain station coast forest street library booth greenhouse datacenter dock bridge observatory alley night_house".split()
SIGNALS="success fail pause pending sync upload download wifi bluetooth stop shield alert input search power heart".split()
ANIMATIONS="reel signal trace cursor fan transfer charge scan working success error stop print pulse".split()
def box(d,x,y,w,h,fill=1,weight=1):d.rectangle((x,y,x+w,y+h),fill=fill,outline=0,width=weight)
def line(d,*p,width=1,fill=0):d.line(p,fill=fill,width=width)
def circle(d,x,y,r,fill=1,weight=1):d.ellipse((x-r,y-r,x+r,y+r),fill=fill,outline=0,width=weight)
def poly(d,p,fill=1):d.polygon(p,fill=fill,outline=0)
def stipple(d,x,y,w,h,step=3):
    for yy in range(y,y+h,step):
        for xx in range(x+(yy-y)%2,x+w,step):d.point((xx,yy),fill=0)
def bolts(d,x,y,w,h):
    for a,b in [(x+2,y+2),(x+w-2,y+2),(x+2,y+h-2),(x+w-2,y+h-2)]:d.point((a,b),fill=0)
def vents(d,x,y,n=6):
    for i in range(n):line(d,(x+i*3,y),(x+i*3,y+5))
def case(d,x,y,w,h):
    box(d,x+2,y+2,w,h,0);box(d,x,y,w,h,1,2);bolts(d,x,y,w,h)
def dial(d,x,y,r=5):
    circle(d,x,y,r);line(d,(x,y),(x+2,y-3),width=2)
def screen(d,x,y,w,h):
    box(d,x,y,w,h,0);line(d,(x+2,y+2),(x+w-2,y+2),fill=1)
def backdrop():
    im,d=scene(88,72);d.rectangle((0,0,87,71),outline=0)
    # Framing uses a thin truss, visible foot rail, and stippled bench shadow.
    line(d,(1,8),(86,8));line(d,(1,65),(86,65))
    for x in range(2,86,7):line(d,(x,7),(x+4,1))
    stipple(d,3,67,82,3,3)
    line(d,(6,9),(6,64));line(d,(81,9),(81,64))
    return im,d
def machine(k):
    im,d=backdrop();x,y=13,15
    if k=="tape":tape(d,18,17)
    elif k=="terminal":crt(d,20,17)
    elif k=="radio":radio(d,21,16)
    elif k=="robot":robot(d,30,17,True)
    elif k=="scope":
        case(d,13,18,61,42);screen(d,18,23,41,24)
        line(d,(20,37),(25,37),(30,28),(35,44),(40,31),(45,37),(57,37),fill=1,width=2);dial(d,66,32);dial(d,66,45);vents(d,20,52)
    elif k=="disk":
        case(d,18,15,51,46);circle(d,43,36,16,0);circle(d,43,36,11);circle(d,43,36,3,0);line(d,(62,52),(49,42),width=4);bolts(d,18,15,51,46)
    elif k=="printer":
        case(d,12,28,63,31);box(d,24,13,39,25);line(d,(29,19),(57,19));line(d,(29,23),(53,23));box(d,19,43,49,4,0);box(d,27,47,34,15);line(d,(31,51),(56,51));line(d,(31,55),(49,55))
    elif k=="modem":
        case(d,13,33,61,23);line(d,(65,33),(65,13),width=2);circle(d,65,12,2,0)
        for a in range(20,50,7):circle(d,a,43,2,0)
        vents(d,53,46,5);line(d,(18,51),(46,51))
    elif k=="fan":
        case(d,21,14,46,49);circle(d,44,39,20);circle(d,44,39,5,0)
        for j in range(5):
            a=j*2*pi/5;poly(d,[(44+int(5*cos(a)),39+int(5*sin(a))),(44+int(18*cos(a+.3)),39+int(18*sin(a+.3))),(44+int(15*cos(a+.95)),39+int(15*sin(a+.95)))],0)
    elif k=="battery":
        case(d,24,18,40,44);box(d,36,12,16,6,0)
        for yy in [24,33,42,51]:box(d,31,yy,26,5,0 if yy>=33 else 1)
        line(d,(43,28),(39,38),(47,38),(43,48),width=2,fill=1)
    elif k=="cpu":
        case(d,23,19,42,42);box(d,30,26,28,28,0)
        for v in range(26,64,6):line(d,(v,12),(v,19),width=2);line(d,(v,61),(v,65),width=2);line(d,(16,v-7),(23,v-7),width=2);line(d,(65,v-7),(72,v-7),width=2)
        circle(d,36,32,2,1);line(d,(38,42),(51,42),fill=1)
    elif k=="tuner":
        case(d,13,24,61,34);screen(d,18,29,43,12)
        for i in range(22,60,5):line(d,(i,30),(i,35),fill=1)
        line(d,(43,30),(43,40),fill=1,width=2);dial(d,64,44,6);vents(d,19,47,8)
    elif k=="patchbay":
        case(d,13,19,61,42)
        for yy in (27,37,47):
            for xx in (22,33,44,55,66):circle(d,xx,yy,3,0)
        d.arc((19,29,57,63),0,180,fill=0,width=2);d.arc((31,39,68,63),0,180,fill=0,width=2)
    elif k=="meter":
        case(d,20,14,49,48);d.arc((27,21,62,54),185,355,fill=0,width=2)
        for a in range(200,350,25):line(d,(44+int(13*cos(a*pi/180)),39+int(13*sin(a*pi/180))),(44+int(17*cos(a*pi/180)),39+int(17*sin(a*pi/180))))
        line(d,(44,39),(57,27),width=2);circle(d,44,39,2,0);dial(d,33,52);dial(d,56,52)
    elif k=="lathe":
        box(d,12,53,63,8,0);case(d,14,22,15,31);case(d,59,28,12,25)
        box(d,29,32,30,9,0);circle(d,31,36,8);line(d,(50,44),(47,29),width=3);dial(d,20,43);box(d,43,45,13,7)
    elif k=="welder":
        case(d,17,22,43,37);screen(d,22,28,30,10);dial(d,39,47,6);vents(d,23,54,8)
        line(d,(59,46),(68,48),(73,40),(63,32),width=2);line(d,(63,32),(58,24),width=3)
        for a,b in [(60,18),(55,21),(65,20),(68,25)]:line(d,(a,b),(62,25))
    elif k=="camera":
        case(d,15,25,58,30);box(d,24,17,17,8);circle(d,44,39,14,0);circle(d,44,39,10);circle(d,44,39,5,0);box(d,61,29,7,6,0);box(d,15,55,58,3,0)
    elif k=="switch":
        case(d,12,28,63,25)
        for a in range(18,67,9):box(d,a,35,6,8,0);line(d,(a+1,41),(a+5,41),fill=1)
        for a in range(19,70,9):d.point((a,48),fill=0)
        line(d,(16,27),(16,18),(30,18));line(d,(62,27),(62,15),(72,15))
    elif k=="server":
        case(d,24,12,40,51)
        for yy in (16,28,40,52):box(d,28,yy,32,8);vents(d,30,yy+1,5);circle(d,56,yy+4,2,0)
    elif k=="clock":
        circle(d,44,36,23,1,2)
        for a in range(0,360,30):line(d,(44+int(17*cos(a*pi/180)),36+int(17*sin(a*pi/180))),(44+int(20*cos(a*pi/180)),36+int(20*sin(a*pi/180))))
        line(d,(44,36),(44,22),width=2);line(d,(44,36),(55,41),width=2);circle(d,44,36,2,0);box(d,22,59,44,4,0)
    elif k=="pump":
        circle(d,40,40,19,1,2);circle(d,40,40,10,0);circle(d,40,40,4)
        box(d,13,33,13,13);box(d,45,15,9,12);case(d,59,30,14,23);line(d,(59,40),(54,40),width=3)
    elif k=="solar":
        poly(d,[(18,19),(65,19),(75,47),(12,47)],0)
        for i in range(1,5):line(d,(18+i*9,20),(12+i*12,46),fill=1)
        for yy in [26,34,41]:line(d,(15,yy),(72,yy),fill=1)
        line(d,(44,47),(44,61),width=3);box(d,28,61,32,2,0)
    elif k=="antenna":
        line(d,(44,17),(44,57),width=3);poly(d,[(44,26),(21,60),(67,60)]);line(d,(44,26),(44,60),width=2)
        for yy in (38,46,54):line(d,(44-(yy-25)//2,yy),(44+(yy-25)//2,yy))
        for r in (9,16,23):d.arc((44-r,18-r,44+r,18+r),205,335,fill=0)
    elif k=="synth":
        case(d,12,23,63,36);screen(d,17,28,25,10)
        for a in (49,57,65):dial(d,a,32,3)
        for a in range(16,72,7):box(d,a,42,6,14);box(d,a+3,42,3,8,0)
    elif k=="floppy":
        case(d,22,14,43,47);box(d,29,15,29,19,0);box(d,39,16,12,14);box(d,29,39,29,17);line(d,(33,45),(53,45));line(d,(33,50),(51,50));circle(d,26,57,1,0)
    elif k=="plotter":
        case(d,12,39,63,20);box(d,20,16,47,34);line(d,(25,44),(25,23));line(d,(25,44),(62,44));line(d,(26,41),(34,33),(42,37),(52,24),(61,28),width=2);line(d,(19,42),(68,42),width=3);box(d,48,39,8,7,0)
    return im
def tool(k):
    im,d=backdrop();cx,cy=44,36
    if k=="wrench":poly(d,[(24,17),(31,14),(39,19),(36,27),(61,52),(57,57),(31,32),(23,30),(19,24),(24,26),(30,22)],0);circle(d,57,53,2,1)
    elif k=="spool":circle(d,44,36,23,0);circle(d,44,36,17);circle(d,44,36,7,0);d.arc((18,12,70,66),15,150,fill=1,width=2);line(d,(62,47),(70,55),(75,53))
    elif k=="toolbox":case(d,14,27,59,32);box(d,32,17,25,10,0);box(d,36,20,17,7);line(d,(15,39),(73,39),width=2);box(d,39,36,10,10)
    elif k=="solder":line(d,(24,22),(59,52),width=10);line(d,(59,52),(69,60),width=3);line(d,(24,22),(17,15),(12,21),width=2);box(d,33,29,9,7,0);d.arc((58,14,78,38),120,280,fill=0)
    elif k=="microscope":box(d,22,56,46,6,0);d.arc((29,17,67,58),270,100,fill=0,width=6);poly(d,[(38,13),(48,18),(36,40),(27,35)],0);box(d,29,41,27,4,0);circle(d,59,42,5)
    elif k=="lantern":box(d,26,21,36,34);box(d,30,26,28,24,0);poly(d,[(44,28),(36,46),(44,49),(52,46)],1);d.arc((31,9,57,27),180,360,fill=0,width=2);box(d,23,55,42,5,0)
    elif k=="drawer":
        case(d,19,14,50,48)
        for y in (18,32,46):box(d,23,y,42,12);box(d,39,y+4,10,3,0)
    elif k=="books":
        for i in range(4):box(d,20+i*12,20+(i%2)*6,10,38-(i%2)*6);line(d,(21+i*12,26+(i%2)*6),(29+i*12,26+(i%2)*6));line(d,(21+i*12,51),(29+i*12,51))
    elif k=="mug":d.arc((55,30,73,49),270,90,fill=0,width=3);box(d,23,25,36,30);d.ellipse((23,20,59,29),fill=0);line(d,(28,54),(53,54));d.arc((28,11,39,23),100,270,fill=0);d.arc((43,9,54,21),100,270,fill=0)
    elif k=="plant":
        poly(d,[(28,42),(60,42),(55,61),(33,61)],0);line(d,(44,42),(44,15),width=2)
        for x,y in [(29,23),(55,18),(32,34),(57,30)]:d.ellipse((x-8,y-5,x+8,y+5),fill=0);line(d,(44,y+4),(x,y))
    elif k=="cable":
        for r in (21,16,11):circle(d,42,37,r);line(d,(42+r,37),(42+r+5,42))
        box(d,63,46,10,9,0);line(d,(73,48),(78,48));line(d,(73,52),(78,52))
    elif k=="plug":case(d,24,24,39,28);line(d,(34,24),(34,13),width=3);line(d,(52,24),(52,13),width=3);line(d,(44,52),(44,63),width=4);vents(d,32,36,7)
    elif k=="fuse":box(d,17,26,54,20);box(d,17,26,12,20,0);box(d,59,26,12,20,0);line(d,(29,36),(36,30),(45,42),(54,30),(59,36),width=2)
    elif k=="chip":
        case(d,25,20,38,35);screen(d,30,25,28,25)
        for y in range(23,54,5):line(d,(16,y),(25,y),width=2);line(d,(63,y),(72,y),width=2)
        circle(d,35,30,2,1)
    elif k=="diode":line(d,(12,36),(24,36),width=2);box(d,24,28,40,16,0);box(d,53,28,5,16);line(d,(64,36),(76,36),width=2)
    elif k=="resistor":line(d,(12,35),(24,35),width=2);box(d,24,27,40,16);line(d,(64,35),(76,35),width=2)
    elif k=="capacitor":d.ellipse((28,18,60,34),fill=0);box(d,28,26,32,23,0);d.ellipse((28,41,60,54),fill=0);line(d,(36,53),(36,63),width=2);line(d,(51,53),(51,63),width=2);line(d,(46,30),(46,43),fill=1);line(d,(41,36),(51,36),fill=1)
    elif k=="badge":poly(d,[(25,17),(63,17),(68,37),(44,59),(20,37)]);poly(d,[(31,23),(57,23),(60,36),(44,50),(28,36)],0);circle(d,44,34,6,1)
    elif k=="envelope":box(d,15,24,58,31,1,2);line(d,(16,25),(44,44),(72,25),width=2);line(d,(15,54),(35,37));line(d,(73,54),(53,37))
    elif k=="archive":case(d,18,20,52,40);box(d,15,15,58,11,0);box(d,34,33,20,10);line(d,(38,38),(50,38));line(d,(22,55),(66,55))
    elif k=="key":circle(d,30,30,13,0);circle(d,30,30,5);poly(d,[(38,34),(65,51),(62,58),(57,55),(59,51),(53,47),(50,51),(45,48)],0)
    elif k=="lock":d.arc((29,13,59,44),180,360,fill=0,width=4);case(d,24,31,40,28);circle(d,44,42,4,0);box(d,42,44,4,8,0)
    elif k=="map":poly(d,[(14,19),(34,25),(53,17),(74,23),(74,55),(53,49),(34,57),(14,51)]);line(d,(34,25),(34,57));line(d,(53,17),(53,49));line(d,(20,46),(30,34),(43,41),(62,27),(68,32),width=2);circle(d,62,27,3,0)
    elif k=="checklist":case(d,24,14,40,47);box(d,35,11,18,8,0)
    elif k=="gear":
        for i in range(12):a=i*pi/6;poly(d,[(44+int(19*cos(a-.13)),36+int(19*sin(a-.13))),(44+int(25*cos(a-.1)),36+int(25*sin(a-.1))),(44+int(25*cos(a+.1)),36+int(25*sin(a+.1))),(44+int(19*cos(a+.13)),36+int(19*sin(a+.13)))],0)
        circle(d,44,36,20,0);circle(d,44,36,11);circle(d,44,36,4,0)
    if k=="resistor":
        for xx in (31,38,46,55):box(d,xx,27,2,16,0)
    if k=="checklist":
        for y in (25,37,49):box(d,29,y,6,6);line(d,(30,y+3),(32,y+5),(36,y),width=1);line(d,(39,y+3),(58,y+3))
    return im
def mugi(d,x,y,pose):
    # Hero sprite at 34 x 43: CRT head, inset screen, wrist joints, chest panel.
    tilt=2 if pose in {"sad","sleep","reading"} else 0
    line(d,(x+17,y),(x+17,y+7));circle(d,x+17,y,2,0)
    d.rounded_rectangle((x+3,y+6+tilt,x+31,y+25+tilt),radius=5,fill=1,outline=0,width=2)
    d.rounded_rectangle((x+7,y+9+tilt,x+27,y+22+tilt),radius=3,fill=0)
    for a in (12,21):
        if pose in {"sleep","sad"}:line(d,(x+a-2,y+17),(x+a+2,y+17),fill=1)
        else:box(d,x+a,y+13,2,5,1)
    case(d,x+9,y+26,17,12);box(d,x+13,y+29,9,4,0);d.point((x+15,y+31),fill=1)
    hands={"wave":((-1,34),(34,13)),"salute":((1,35),(28,7)),"run":((0,25),(34,39)),"celebrate":((0,11),(34,11)),"sitting":((4,38),(30,38)),"carrying":((3,30),(31,30)),"repair":((1,34),(34,25)),"soldering":((4,35),(35,34)),"typing":((3,34),(35,34)),"aerial":((3,36),(34,16)),"umbrella":((2,34),(34,20)),"reading":((6,33),(29,33)),"inspect":((3,36),(33,20))}
    left,right=hands.get(pose,((2,36),(33,35)))
    for sx,sy,hx,hy in [(10,28,*left),(25,28,*right)]:
        line(d,(x+sx,y+sy),(x+(sx+hx)//2,y+(sy+hy)//2),(x+hx,y+hy),width=2);circle(d,x+hx,y+hy,2)
    if pose=="run":line(d,(x+13,y+37),(x+5,y+43),width=3);line(d,(x+22,y+37),(x+30,y+41),width=3)
    elif pose=="sitting":box(d,x+7,y+37,23,4,0)
    else:box(d,x+9,y+38,7,5,0);box(d,x+21,y+38,7,5,0)
def pose(k):
    im,d=backdrop();x,y=26,17
    if k=="sleep":
        box(d,13,54,60,7);d.arc((12,37,29,57),180,360,fill=0);mugi(d,28,18,k)
        for a,b in [(60,17),(66,11),(73,5)]:line(d,(a,b),(a+4,b),(a,b+4),(a+4,b+4))
    elif k=="sitting":
        box(d,26,46,36,17);mugi(d,26,12,k)
    else:mugi(d,x,y,k)
    if k=="wave":
        for x1,y1 in [(61,27),(65,21),(63,16)]:line(d,(x1,y1),(x1+4,y1-3))
    elif k=="soldering":
        box(d,51,54,27,8);line(d,(58,49),(68,55),width=3);line(d,(68,55),(72,52));d.arc((65,39,76,53),60,250,fill=0)
    elif k=="tea":
        box(d,61,47,11,10);d.arc((70,49,78,55),270,90,fill=0);d.arc((62,32,68,45),90,270,fill=0)
    elif k=="carrying":
        box(d,34,41,23,17);line(d,(34,41),(57,58));line(d,(57,41),(34,58))
    elif k=="inspect":
        circle(d,66,30,8);line(d,(61,37),(57,44),width=3);circle(d,66,30,5)
    elif k=="salute":
        poly(d,[(24,24),(31,15),(53,15),(60,24)],0)
    elif k=="run":
        for yy in (43,48,53):line(d,(10,yy),(22,yy))
    elif k=="reading":
        poly(d,[(31,42),(43,44),(55,42),(55,55),(43,58),(31,55)]);line(d,(43,44),(43,58))
    elif k=="typing":
        box(d,11,52,64,10);box(d,13,36,17,15,0)
        for xx in range(16,70,5):d.point((xx,56),fill=0)
    elif k=="aerial":
        line(d,(69,16),(69,58),width=2)
        for yy in (19,25,31):line(d,(60,yy),(77,yy))
    elif k=="celebrate":
        for xx,yy in [(12,18),(18,31),(69,17),(73,38),(17,11),(63,10)]:line(d,(xx-2,yy),(xx+2,yy));line(d,(xx,yy-2),(xx,yy+2))
    elif k=="sad":
        poly(d,[(55,34),(58,39),(55,43),(52,39)],0);line(d,(11,61),(20,61))
    elif k=="curious":
        d.arc((60,12,72,25),180,360,fill=0,width=2);line(d,(72,18),(66,25),(66,29),width=2);circle(d,66,33,1,0)
    elif k=="scan":
        for yy in (30,35,40):line(d,(59,yy),(78,yy))
        box(d,72,23,6,22)
    elif k=="charging":
        box(d,12,44,12,14);line(d,(24,50),(34,50),width=2);poly(d,[(43,26),(37,36),(44,36),(40,44),(51,32),(44,32)],0)
    elif k=="repair":
        line(d,(60,40),(74,54),width=3);poly(d,[(58,37),(65,36),(66,43),(62,45)],0)
    elif k=="sweep":
        line(d,(59,42),(70,59),width=2);poly(d,[(65,55),(78,54),(79,62),(65,62)],0)
    elif k=="umbrella":
        d.pieslice((17,8,76,45),180,360,fill=0);line(d,(47,26),(47,53),width=2)
        for xx in (10,19,70,79):line(d,(xx,35),(xx-2,40))
    return im
def hill(d,points):
    poly(d,points+[(86,64),(1,64)],1)
    for a,b in zip(points,points[1:]):line(d,a,b)
def house(d,x,y,w,h):
    box(d,x,y,w,h);poly(d,[(x-3,y),(x+w//2,y-10),(x+w+3,y)],0)
    box(d,x+3,y+4,5,6,0);box(d,x+w-9,y+4,5,6,0);box(d,x+w//2-2,y+h-9,5,9,0)
def pine(d,x,y,h):
    line(d,(x,y),(x,y+h),width=2)
    for i in range(3):poly(d,[(x,y+i*h//4),(x-4-i*2,y+(i+1)*h//4+3),(x+4+i*2,y+(i+1)*h//4+3)],0)
def place(k):
    im,d=scene(88,72);d.rectangle((0,0,87,71),outline=0);line(d,(1,61),(86,61));stipple(d,2,63,84,7)
    if k=="workshop":
        poly(d,[(4,20),(16,8),(72,8),(84,20)],0);box(d,10,20,68,41);crt(d,13,24);robot(d,51,22);line(d,(7,60),(81,60),width=2)
    elif k=="rooftop":
        for x,h in [(2,20),(16,30),(37,18),(57,25),(73,34)]:box(d,x,61-h,12,h,1)
        line(d,(44,12),(44,59),width=2);line(d,(30,20),(58,20));line(d,(33,25),(55,25));line(d,(38,30),(50,30))
        for y in (38,46,54):
            for x in (6,21,41,62,78):d.point((x,y),fill=0)
    elif k=="mountain":
        poly(d,[(1,52),(28,16),(42,36),(59,12),(86,52)],1);poly(d,[(19,28),(28,16),(37,29),(29,26),(25,30)],0);poly(d,[(51,24),(59,12),(67,25),(60,22)],0);house(d,30,44,20,17);line(d,(1,42),(20,42))
    elif k=="station":
        box(d,8,27,72,29);poly(d,[(3,27),(17,16),(73,16),(85,27)],0)
        for x in (15,40,65):box(d,x,32,12,18)
        line(d,(1,60),(86,60));line(d,(1,66),(86,66))
        for x in range(4,85,10):line(d,(x,60),(x+3,66))
    elif k=="coast":
        circle(d,68,13,7);poly(d,[(1,43),(20,31),(39,43),(55,29),(86,43)],0)
        for y in (47,53,58):line(d,(4,y),(25,y),(31,y-2),(45,y),(83,y))
        box(d,14,21,8,26);box(d,11,15,14,7,0)
    elif k=="forest":
        for xx,y,h in [(12,17,42),(30,12,49),(45,24,36),(64,8,52),(78,21,39)]:pine(d,xx,y,h)
        poly(d,[(37,61),(42,42),(48,42),(60,61)],1)
    elif k=="street":
        house(d,8,29,25,32);house(d,53,21,26,40);line(d,(43,23),(43,59),width=2);box(d,38,21,10,4,0)
        line(d,(33,61),(40,43));line(d,(53,61),(48,43))
    elif k=="library":
        box(d,6,13,76,48)
        for yy in (15,36):
            for i in range(12):box(d,9+i*6,yy+(i%3),4,17-(i%3),0 if i%4==0 else 1)
        box(d,6,33,76,3,0);box(d,6,54,76,3,0)
    elif k=="booth":
        box(d,17,19,54,43);poly(d,[(11,19),(23,10),(65,10),(77,19)],0);screen(d,22,26,29,22);box(d,55,27,11,35);circle(d,58,43,1,0);box(d,23,51,27,4,0)
    elif k=="greenhouse":
        poly(d,[(8,59),(8,28),(25,11),(63,11),(80,28),(80,59)],1)
        line(d,(8,28),(80,28));line(d,(25,11),(25,59));line(d,(63,11),(63,59));line(d,(44,11),(44,59))
        for x in (17,35,53,71):line(d,(x,56),(x,40));d.ellipse((x-5,39,x+1,47),fill=0);d.ellipse((x,43,x+5,50),fill=0)
    elif k=="datacenter":
        for xx in (7,28,49,70):
            box(d,xx,15,16,46)
            for yy in range(19,59,9):box(d,xx+2,yy,12,6,0);d.point((xx+12,yy+3),fill=1)
        line(d,(1,9),(86,9));line(d,(14,9),(14,15));line(d,(77,9),(77,15))
    elif k=="dock":
        for yy in (45,51,57):line(d,(1,yy),(21,yy),(29,yy-2),(54,yy),(85,yy))
        poly(d,[(11,34),(54,34),(47,46),(18,46)],0);box(d,26,25,15,9);line(d,(34,25),(34,12))
        box(d,58,27,27,5,0);line(d,(63,32),(63,58),width=2);line(d,(79,32),(79,58),width=2)
    elif k=="bridge":
        line(d,(2,42),(85,42),width=4)
        for x in (20,67):box(d,x,11,4,49,0)
        d.arc((20,5,70,43),0,180,fill=0,width=2)
        for x in range(26,67,7):line(d,(x,42),(x,30))
        line(d,(2,42),(22,11),width=2);line(d,(69,11),(85,42),width=2)
    elif k=="observatory":
        d.pieslice((16,18,72,73),180,360,fill=1,outline=0,width=2);box(d,16,45,56,16);poly(d,[(39,28),(69,10),(74,16),(44,35)],0)
        for x,y in [(8,12),(23,5),(77,29),(82,9)]:line(d,(x-1,y),(x+1,y));line(d,(x,y-1),(x,y+1))
    elif k=="alley":
        box(d,2,9,27,52,0);box(d,60,12,26,49,0)
        for y in (15,27,39):box(d,9,y,12,6,1);box(d,66,y,13,6,1)
        line(d,(29,61),(41,40));line(d,(60,61),(50,40))
        for x in range(32,62,7):line(d,(x,10),(x-3,18));line(d,(x+3,24),(x,32))
    elif k=="night_house":
        box(d,1,1,86,59,0);circle(d,70,14,7,1);house(d,19,31,49,30)
        for x,y in [(7,12),(34,7),(48,19),(80,27)]:d.point((x,y),fill=1)
        line(d,(44,61),(44,70),width=2)
    return im
def signal(k):
    im,d=backdrop();circle(d,44,36,25,1,2)
    if k=="success":line(d,(27,36),(39,48),(61,24),width=5)
    elif k=="fail":line(d,(29,21),(59,51),width=5);line(d,(59,21),(29,51),width=5)
    elif k=="pause":box(d,32,20,8,32,0);box(d,48,20,8,32,0)
    elif k=="pending":
        circle(d,44,36,17);line(d,(44,36),(44,24),width=3);line(d,(44,36),(54,41),width=3)
    elif k=="sync":
        d.arc((27,19,61,51),200,20,fill=0,width=3);d.arc((27,19,61,51),20,200,fill=0,width=3)
        poly(d,[(25,34),(27,24),(34,32)],0);poly(d,[(63,38),(61,48),(54,40)],0)
    elif k in ("upload","download"):
        if k=="upload":poly(d,[(44,17),(60,34),(50,34),(50,49),(38,49),(38,34),(28,34)],0)
        else:poly(d,[(38,22),(50,22),(50,37),(60,37),(44,54),(28,37),(38,37)],0)
        line(d,(27,56),(61,56),width=2)
    elif k=="wifi":
        for r in (20,13,6):d.arc((44-r,39-r,44+r,39+r),220,320,fill=0,width=3)
        circle(d,44,43,3,0)
    elif k=="bluetooth":line(d,(44,17),(44,55),(57,43),(31,23),width=3);line(d,(31,48),(57,29),(44,17),width=3)
    elif k=="stop":box(d,28,20,32,32,0)
    elif k=="shield":poly(d,[(27,23),(44,17),(61,23),(58,41),(44,55),(30,41)],0);line(d,(34,35),(41,43),(54,29),fill=1,width=3)
    elif k=="alert":poly(d,[(44,16),(66,53),(22,53)],0);line(d,(44,28),(44,40),fill=1,width=3);circle(d,44,46,2,1)
    elif k=="input":box(d,23,25,42,22,0);line(d,(29,30),(36,36),(29,42),fill=1,width=2);line(d,(42,42),(58,42),fill=1,width=2)
    elif k=="search":circle(d,39,30,13,0);circle(d,39,30,9);line(d,(49,40),(61,52),width=5)
    elif k=="power":d.arc((27,19,61,53),-45,225,fill=0,width=4);line(d,(44,17),(44,36),width=4)
    elif k=="heart":d.ellipse((23,22,46,43),fill=0);d.ellipse((42,22,65,43),fill=0);poly(d,[(23,34),(65,34),(44,55)],0)
    return im
def animation(k,frame):
    im,d=scene(24,24);box(d,0,0,23,23);f=frame
    if k=="reel":
        circle(d,12,12,9,0);circle(d,12,12,2)
        for i in range(3):
            a=(i*2*pi/3)+f*pi/4;circle(d,12+int(5*cos(a)),12+int(5*sin(a)),2,1)
    elif k=="signal":
        for r in (4,7,10)[:f+1]:d.arc((12-r,16-r,12+r,16+r),210,330,fill=0,width=2)
        circle(d,12,17,2,0)
    elif k=="trace":
        pts=[(2,12),(5,12),(8,5+f*2),(11,18-f),(15,6+f),(19,12),(21,12)];line(d,*pts,width=2)
    elif k=="cursor":
        line(d,(4,6),(10,12),(4,18),width=2);box(d,13,16,3+f*2,2,0)
    elif k=="fan":
        circle(d,12,12,9)
        for i in range(4):
            a=i*pi/2+f*pi/6;poly(d,[(12,12),(12+int(8*cos(a)),12+int(8*sin(a))),(12+int(7*cos(a+.85)),12+int(7*sin(a+.85)))],0)
    elif k=="transfer":
        box(d,2,5,6,13);box(d,16,5,5,13);box(d,8+f*3,10,3,3,0)
    elif k=="charge":
        box(d,4,6,15,12);box(d,19,9,2,6,0)
        for i in range(f+1):box(d,6+i*4,8,2,8,0)
    elif k=="scan":
        circle(d,12,12,9);line(d,(12,3),(12,21));line(d,(3,12),(21,12));a=f*pi/3;line(d,(12,12),(12+int(8*cos(a)),12+int(8*sin(a))),width=2)
    elif k=="working":
        d.rounded_rectangle((3,4,20,16),radius=4,fill=0);box(d,7,8,2,3,1);box(d,14,8,2,3,1);line(d,(7,17),(7,21));line(d,(16,17),(16,21));line(d,(14,3),(17+f,1+f))
    elif k=="success":
        line(d,(4,12),(9,17),width=3);line(d,(9,17),(13+f*3,13-f*3),width=3)
    elif k=="error":
        poly(d,[(12,3),(21,20),(3,20)],0);line(d,(12,8),(12,13+f),fill=1,width=2);circle(d,12,17,1,1)
    elif k=="stop":
        box(d,4+f,4+f,15-2*f,15-2*f,0);line(d,(4,21),(20,21))
    elif k=="print":
        box(d,4,4,16,8,0);box(d,7,11,10,5+f*2);line(d,(9,13),(15,13))
    elif k=="pulse":
        line(d,(2,12),(7,12),(10,7-f),(13,16+f),(16,12),(21,12),width=2)
    return im
def home_scene(period):
    """A wide establishing view, matching the physical three controls below it."""
    im,d=scene(250,76);night=period=="night";dusk=period=="dusk";dawn=period=="dawn"
    sky=0 if night else 1
    d.rectangle((0,0,249,75),fill=sky)
    if night:
        for x,y in [(7,5),(23,11),(38,2),(196,7),(227,3),(245,13),(14,27),(239,28)]:d.point((x,y),fill=1)
        d.ellipse((215,4,228,17),fill=1);d.ellipse((219,2,230,14),fill=0)
    else:
        sun_x=13 if dawn else 232 if dusk else 220
        circle(d,sun_x,12,8,1,1)
        if dawn or dusk:line(d,(sun_x-12,20),(sun_x+12,20))
    # Mountain horizon and telephone wires beyond the workshop.
    for offset in (0,194):
        poly(d,[(offset,49),(offset+13,31),(offset+25,41),(offset+37,25),(offset+55,48),(offset+55,61),(offset,61)],1)
        for x in range(offset+3,offset+55,6):line(d,(x,54),(x+3,50))
    line(d,(8,35),(8,67),width=2);line(d,(2,42),(15,42),width=2);line(d,(5,35),(11,35));line(d,(8,39),(42,30))
    # Workshop structure: extended eaves, roof tiles, exposed rafters.
    poly(d,[(21,24),(43,5),(208,5),(230,24)],0)
    for x in range(32,224,9):line(d,(x,22),(x+9,10),fill=1)
    box(d,30,24,191,43,1);line(d,(31,25),(219,25),width=2)
    for x in (31,90,165,218):box(d,x,25,3,42,0)
    line(d,(30,66),(221,66),width=3)
    # Actual hand-drawn set dressing: floorboards, wiring, ceiling lamp, shelves.
    for x in range(33,218,8):line(d,(x,69),(x+4,74))
    for xx in (40,103,173):
        line(d,(xx,32),(xx+42,32),width=2)
        for i in range(3):box(d,xx+3+i*13,27,9,4,0 if (i%2)==0 else 1)
    line(d,(129,25),(129,31));poly(d,[(121,31),(137,31),(142,35),(116,35)],0)
    # Centered instruments align with the three touchscreen nameplates.
    crt(d,40,28);tape(d,112,24);radio(d,173,23);robot(d,84,34)
    # Tool tray, hanging lead, pot and newspaper pile at the edges.
    line(d,(97,26),(97,38),(102,42));circle(d,101,42,2)
    box(d,21,56,7,9,0);line(d,(24,56),(24,46));d.ellipse((18,47,24,51),fill=0);d.ellipse((24,45,29,50),fill=0)
    for y in (61,63):line(d,(226,y),(242,y))
    if dusk or night:
        stipple(d,35,34,4,29,2);stipple(d,213,34,4,29,2)
    line(d,(0,74),(249,74),width=2)
    return im

def png64(im):
    b=io.BytesIO();im.save(b,format="PNG");return base64.b64encode(b.getvalue()).decode()
def asset_name(category,k):
    return {"machine":"","tool":"tool_","pose":"mugi_","place":"loc_","signal":"sig_"}[category]+k
def group_for(category,k):
    if category=="machine":
        return {"tape":"reel","radio":"signal","scope":"trace","terminal":"cursor","fan":"fan","printer":"print","plotter":"print","battery":"charge","solar":"charge","antenna":"signal","disk":"transfer","floppy":"transfer","camera":"scan","meter":"pulse","clock":"pulse","modem":"signal","switch":"transfer","server":"transfer"}.get(k,"working")
    if category=="signal":return {"wifi":"signal","bluetooth":"signal","upload":"transfer","download":"transfer","search":"scan","power":"charge"}.get(k,"pulse")
    return "working" if category=="pose" else "pulse"
def gen():
    items=[]
    for cat,keys,func in [("machine",MACHINES,machine),("tool",TOOLS,tool),("pose",POSES,pose),("place",PLACES,place),("signal",SIGNALS,signal)]:
        for k in keys:
            name=asset_name(cat,k);im=func(k)
            items.append({"id":name,"label":k.replace("_"," ").title() if cat!="pose" else "Mugi "+k.title(),"category":cat,"animation":group_for(cat,k),"image":im})
    assert len(items)>=100
    assert len({hashlib.sha256(i["image"].tobytes()).digest() for i in items})==len(items),"Duplicate images"
    catalog=[{**{k:v for k,v in i.items() if k!="image"},"preview":png64(i["image"])} for i in items]
    (ROOT/"services/solomon_art_catalog.json").write_text(json.dumps(catalog,separators=(",",":")))
    (ROOT/"services/solomon_motion_catalog.json").write_text(json.dumps({name:[png64(animation(name,f)) for f in range(3)] for name in ANIMATIONS},separators=(",",":")))
    src=ROOT/"src/assets"
    declarations=[]
    index=[]
    for n in range(0,len(items),12):
        chunks=[]
        for i in items[n:n+12]:
            name="sol_a_"+i["id"];thumb=i["image"].resize((24,20),Image.Resampling.NEAREST)
            chunks.extend([descriptor(name,i["image"]),descriptor(name+"_thumb",thumb)])
            declarations.extend([f"extern const lv_image_dsc_t {name};",f"extern const lv_image_dsc_t {name}_thumb;"])
            index.append('{"'+i["id"]+'","'+i["animation"]+'",&'+name+",&"+name+"_thumb}")
        (src/f"sol_atlas_{n//12:02}.c").write_text('#include "solomon_collection.h"\n'+''.join(chunks))
    homes=[]
    for period in ("dawn","day","dusk","night"):
        symbol="sol_home_"+period
        homes.append(descriptor(symbol,home_scene(period)))
        declarations.append(f"extern const lv_image_dsc_t {symbol};")
    (src/"sol_atlas_home.c").write_text('#include "solomon_collection.h"\n'+''.join(homes))
    frames=[]
    for name in ANIMATIONS:
        for f in range(3):
            symbol=f"sol_anim_{name}_{f}";im=animation(name,f);frames.append(descriptor(symbol,im))
            declarations.append(f"extern const lv_image_dsc_t {symbol};")
    (src/"sol_atlas_motion.c").write_text('#include "solomon_collection.h"\n'+''.join(frames))
    indexc='#include "solomon_collection.h"\n#include <string.h>\n'+'\n'.join(declarations)+'\nstatic const sol_art_entry entries[]={\n'+',\n'.join(index)+'\n};\n'
    indexc+='const sol_art_entry *sol_art_find(const char *id){for(unsigned i=0;i<sizeof(entries)/sizeof(entries[0]);i++){if(!strcmp(entries[i].id,id))return &entries[i];}return &entries[0];}\n'
    indexc+='typedef struct {const char *name;const lv_image_dsc_t *image[3];} motion;\nstatic const motion motions[]={\n'+',\n'.join('{"'+k+'",{'+','.join('&sol_anim_'+k+'_'+str(f) for f in range(3))+'}}' for k in ANIMATIONS)+'\n};\n'
    indexc+='const lv_image_dsc_t *sol_motion_frame(const char *name,unsigned frame){for(unsigned i=0;i<sizeof(motions)/sizeof(motions[0]);i++){if(!strcmp(motions[i].name,name))return motions[i].image[frame%3];}return motions[0].image[frame%3];}\n'
    indexc+='const lv_image_dsc_t *sol_home_art(unsigned hour){return hour<5||hour>=20?&sol_home_night:hour<8?&sol_home_dawn:hour<17?&sol_home_day:&sol_home_dusk;}\n'
    (src/"sol_atlas_index.c").write_text(indexc)
    (src/"solomon_collection.h").write_text('#pragma once\n#include "lvgl/lvgl.h"\ntypedef struct {const char *id,*animation;const lv_image_dsc_t *image,*thumb;} sol_art_entry;\nconst sol_art_entry *sol_art_find(const char *id);\nconst lv_image_dsc_t *sol_motion_frame(const char *name,unsigned frame);\nconst lv_image_dsc_t *sol_home_art(unsigned hour);\n')
    # contact sheet: upscaled native art, no grey antialias on the device.
    sheet=Image.new("RGB",(8*100,((len(items)+7)//8)*92),"#e8e6d9");d=ImageDraw.Draw(sheet)
    for j,i in enumerate(items):
        x=(j%8)*100+6;y=(j//8)*92+2;sheet.paste(i["image"].convert("RGB"),(x,y));d.text((x,y+73),i["id"],fill="black")
    sheet.save(ROOT/"design/collection-preview.png")
    home=Image.new("1",(250,76*4),1)
    for n,period in enumerate(("dawn","day","dusk","night")):home.paste(home_scene(period),(0,76*n))
    home.resize((750,912),Image.Resampling.NEAREST).save(ROOT/"design/home-variants.png")
    print(f"{len(items)} unique illustrations; {len(ANIMATIONS)} motion sequences; {len(ANIMATIONS)*3} frames")
if __name__=="__main__":gen()
