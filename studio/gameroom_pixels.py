"""Pixel Sabri stretching for the game room breaks (Soaad's hedgehog, drawn as 4-green pixels; keep her design)."""

import math
from PIL import Image, ImageDraw, ImageFont
G=[(15,56,15),(48,98,48),(139,172,15),(155,188,15)]      # darkest .. lightest
D,M,L,B=0,1,2,3
def sabri(d,cx,cy,tilt=0,eyes='open',body=(12,11),hood=True):
    bw,bh=body
    d.ellipse((cx-bw,cy-bh,cx+bw,cy+bh),fill=M,outline=D)               # his round shawl body
    hx,hy=cx+round(math.sin(math.radians(tilt))*10),cy-bh-6+round(abs(math.sin(math.radians(tilt)))*3)
    d.ellipse((hx-9,hy-8,hx+9,hy+8),fill=D)                              # chestnut hood
    t=math.radians(tilt); tip=(hx+round(math.sin(t)*14),hy-round(math.cos(t)*14))
    d.polygon([(hx-6,hy-4),(hx+6,hy-4),tip],fill=D)
    d.ellipse((hx-6,hy-3,hx+6,hy+7),fill=B)                              # face
    if eyes=='open': d.point([(hx-3,hy+2),(hx+3,hy+2)],fill=D)
    else: d.line([(hx-4,hy+2),(hx-2,hy+2)],fill=D); d.line([(hx+2,hy+2),(hx+4,hy+2)],fill=D)
    d.point([(hx-5,hy+4),(hx+5,hy+4)],fill=L)                           # cheeks
    return hx,hy
def limb(d,a,b,w=3,col=M,hand=True):
    d.line([a,b],fill=D,width=w+2); d.line([a,b],fill=col,width=w)
    if hand: d.ellipse((b[0]-2,b[1]-2,b[0]+2,b[1]+2),fill=B,outline=D)
def feet(d,cx,cy):
    for x in (cx-7,cx+3): d.ellipse((x,cy,x+5,cy+3),fill=B,outline=D)
def pose(name):
    im=Image.new('P',(48,48),3); im.putpalette(sum(G,())+(0,)*756); d=ImageDraw.Draw(im)
    d.line([(2,44),(45,44)],fill=L)                                     # floor line
    cx,cy=24,31
    if name=='reach_b':
        sabri(d,cx,cy); limb(d,(cx-10,cy-6),(cx-15,cy-23)); limb(d,(cx+10,cy-6),(cx+15,cy-23)); feet(d,cx,cy+10)
    elif name=='side_b':
        sabri(d,cx,cy,tilt=12); limb(d,(cx-10,cy-6),(cx-2,cy-29)); limb(d,(cx+10,cy-6),(cx+16,cy-26)); feet(d,cx,cy+10)
    elif name=='reach':      # arms up over his head
        sabri(d,cx,cy); limb(d,(cx-10,cy-6),(cx-13,cy-27)); limb(d,(cx+10,cy-6),(cx+13,cy-27)); feet(d,cx,cy+10)
    elif name=='side':     # lean to the side, arms up
        sabri(d,cx,cy,tilt=22); limb(d,(cx-10,cy-6),(cx+3,cy-28)); limb(d,(cx+10,cy-6),(cx+18,cy-24)); feet(d,cx,cy+10)
    elif name=='neck':     # head tilt, eyes closed, hand on head
        hx,hy=sabri(d,cx,cy,tilt=-28,eyes='closed'); limb(d,(cx-10,cy-5),(hx-4,hy-9)); limb(d,(cx+10,cy-2),(cx+13,cy+7)); feet(d,cx,cy+10)
    elif name=='shoulders':# shoulder rolls
        sabri(d,cx,cy); limb(d,(cx-11,cy-3),(cx-14,cy+6)); limb(d,(cx+11,cy-3),(cx+14,cy+6)); feet(d,cx,cy+10)
        for s in (-1,1): d.arc((cx+s*15-5,cy-14,cx+s*15+5,cy-4),200,520,fill=D)
    elif name=='twist':    # seated twist
        d.rectangle((cx-14,cy+8,cx+14,cy+12),fill=L,outline=D)          # little stool
        sabri(d,cx,cy-2,tilt=-15); limb(d,(cx-6,cy-4),(cx+15,cy-6)); limb(d,(cx+6,cy-6),(cx+18,cy+1))
    elif name=='fold':     # forward fold, reaching for his toes
        d.ellipse((cx-12,cy-6,cx+12,cy+10),fill=M,outline=D); hx,hy=cx-13,cy+4
        d.ellipse((hx-8,hy-7,hx+8,hy+7),fill=D); d.polygon([(hx-3,hy-6),(hx+5,hy-4),(hx-12,hy-12)],fill=D)
        d.ellipse((hx-6,hy-1,hx+4,hy+7),fill=B); d.line([(hx-3,hy+3),(hx-1,hy+3)],fill=D)
        limb(d,(cx-4,cy+2),(cx-9,cy+11)); feet(d,cx-4,cy+10)
    elif name=='child':    # child's pose: curled forward, arms out
        d.ellipse((cx-8,cy-2,cx+16,cy+12),fill=M,outline=D); hx,hy=cx-10,cy+8
        d.ellipse((hx-7,hy-6,hx+7,hy+6),fill=D); limb(d,(hx-2,hy+3),(hx-14,hy+4)); d.point([(hx-3,hy+2)],fill=B)
    elif name=='breathe':  # sitting, eyes closed, breathing
        sabri(d,cx,cy,eyes='closed'); limb(d,(cx-11,cy-1),(cx-5,cy+7)); limb(d,(cx+11,cy-1),(cx+5,cy+7)); feet(d,cx,cy+10)
        for i,(x,y) in enumerate([(cx+15,cy-20),(cx+19,cy-25),(cx+16,cy-30)]): d.point([(x,y)],fill=L if i%2 else M)
    return im
POSES=[('reach','REACH UP','x5 slow breaths'),('side','SIDE STRETCH','10 sec each side'),('neck','NECK TILT','ear to shoulder'),
       ('shoulders','SHOULDER ROLLS','x5 back, x5 front'),('twist','SEATED TWIST','hold 15 sec'),('fold','TOUCH TOES','let your head hang'),
       ('child',"CHILD'S POSE",'breathe slowly'),('breathe','DEEP BREATHS','in 4, out 6')]
def card(k,title,sub,scale=6):
    W,H=300,330; im=Image.new('RGB',(W,H),G[3]); d=ImageDraw.Draw(im)
    s=pose(k).convert('RGB').resize((48*scale,48*scale),Image.NEAREST); im.paste(s,((W-48*scale)//2,8))
    f=ImageFont.truetype(str(__import__('pathlib').Path(__file__).resolve().parent/'assets/fonts/DejaVuSansMono-Bold.ttf'),22); f2=ImageFont.truetype(str(__import__('pathlib').Path(__file__).resolve().parent/'assets/fonts/DejaVuSansMono-Bold.ttf'),16)
    d.text((W/2,300-0),title,font=f,fill=G[0],anchor='mm'); d.text((W/2,322),sub,font=f2,fill=G[1],anchor='mm')
    return im
