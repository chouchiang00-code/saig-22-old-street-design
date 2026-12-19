"""Buildings and river scenery. Generalised ornament, never claimed as a survey."""
from __future__ import annotations
import math
import random
from architecture import cloud,bird,street,mansion,plane_leaf
from patterns import seal_building,boat
from local_draw import path,curl,arc,facet,tide,leaf
from vector import mix

def bridge(p,c,small=False):
    i,g,a,w=c['ink'],c['amber'],c['color'],c['cream']
    # Rhythmic truss spans on masonry piers, with pillars visible below both decks.
    for j in range(-70,90,20):
        q=p.at(j,0,.53,1)
        q.poly([(-6,3),(6,3),(8,36),(-8,36)],i)
        q.poly([(-4,7),(0,7),(-1,31),(-6,31)],c['gold'])
        q.box(-10,30,20,7,i)
        q.box(-9,7,18,3,c['coral'])
    for k in range(3):
        q=p.at(-90+k*60,0)
        q.line([(0,-21),(60,-21)],i,3.3)
        q.line([(0,-17),(60,-17)],a,2.1)
        for j in range(3):
            x=j*20
            q.line([(x,0),(x+10,-18),(x+20,0)],i,2.2 if small else 1.8)
            if not small:q.line([(x+10,-18),(x+10,2)],a,1.55)
        if not small:
            q.line([(0,-22),(0,-28),(4,-28)],i,1.1)
            q.oval(4,-28,.91,g)
    p.box(-100,-1,200,8,i)
    p.box(-100,.5,200,2.4,a)
    p.box(-100,-23,200,3,i)
    for j in (-94,94):
        q=p.at(j,0)
        q.box(-6,-52,12,49,i)
        q.box(-4,-46,6,35,c['coral'])
        q.box(-7,-54,14,4,i)
        q.box(-9,-57,18,3,g)
        q.line([(0,-58),(0,-68)],i,1.4)
        q.oval(0,-68,1.7,a)
        if not small:
            for y in (-42,-35,-28):q.box(-3,y,4,4,w)
    if not small:
        for j in (-70,-17,48):
            q=p.at(j,-25)
            q.box(-6,-4,13,4,c['red'])
            q.box(-4,-3,7,2,w)
            q.oval(-3,0,1,i);q.oval(4,0,1,i)

def tower(p,c,small=False):
    # Five shadowed eaves, simple lantern windows, and a continuous plinth.
    i,w,g,a=c['ink'],c['paper'],c['amber'],c['red']
    p.box(-83,73,166,12,i)
    p.box(-72,67,144,7,g)
    p.box(-88,85,176,5,a)
    for row in reversed(range(5)):
        scale=.58+row*.1;y=-56+row*27
        q=p.at(0,y,scale,1)
        q.box(-55,0,110,26,a)
        for j in range(-2,3):
            q.box(22*j-8,6,16,18,i)
            q.box(22*j-6,8,9,13,g)
            if not small:q.box(22*j-2,6,1.65,18,a)
        q.box(-61,22,122,6,i)
        q.box(-57,21,114,3,w)
        path(q,'M-92 -16 C-57 -1 -37 -20 0 -27 37 -20 57 -1 92 -16 L70 1 C21 5 -23 5 -70 1 Z',i)
        path(q,'M-86 -12 C-38 0 -27 -20 0 -21 27 -20 38 0 86 -12 L68 -4 C25 -2 -25 -2 -68 -4 Z',g)
        curl(q,'M-79 -3 C-33 1 32 1 79 -3',c['red'],2.7)
        if not small:
            for j in (-64,64):q.line([(j,0),(j,14)],c['ochre'],1.5);q.oval(j,15,3,g)
    p.line([(0,-86),(0,-102)],i,3)
    p.oval(0,-95,5,g,i,2.6)

def shop(p,c,small=False):
    """A red-brick corner shop: arched transom, strip awning, light and flower pots."""
    i,w,a,g=c['ink'],c['cream'],c['color'],c['amber']
    p.box(-80,-66,160,145,c['brick'],i,3.8)
    p.box(-76,4,152,73,i)
    p.box(-88,79,176,7,i)
    p.box(-94,89,188,4,a)
    for j in (-51,0,51):
        q=p.at(j,-18)
        q.oval(0,-20,15,i,w,3)
        q.box(-15,-20,30,22,i)
        q.box(-15,-15,30,12,g)
        q.box(-17,2,34,4,w)
        if not small:
            q.line([(-16,-17),(16,-17)],w,2)
            q.line([(0,-35),(0,0)],w,2.6)
            q.line([(-10,-29),(0,-18),(10,-29)],w,1.8)
    p.box(-86,-72,172,9,i)
    p.box(-91,-78,182,7,g,i,2)
    p.box(-54,-85,108,6,i)
    path(p,'M-34 -85 C-21 -101 21 -101 34 -85 Z',a,i,2.5)
    p.box(-16,18,32,58,c['shade'],w,3)
    p.box(-11,23,22,26,c['sky'])
    p.oval(9,58,2,g)
    if not small:p.box(-11,55,13,14,a)
    for sign in (-1,1):
        q=p.at(0,0,sign,1)
        q.box(24,21,43,43,c['sky'],w,2)
        q.box(24,45,43,19,g)
        q.box(21,63,51,7,c['shade'])
        for j in (39,53):q.line([(j,22),(j,65)],i,2.4)
        q.line([(44,21),(44,30)],i,2)
        path(q,'M35 36 L42 28 46 28 53 36 Z',w)
        if not small:
            q.oval(44,38,3,g)
            for k in range(4):
                q.line([(29+k*8,59),(29+k*8,52-k%2*4)],a,4.5)
    for j in range(12):
        l=-77+j*154/12;u=-87+j*174/12
        co=w if j%2==0 else a
        p.poly([(l,-11),(l+13,-11),(u+14.6,9),(u,9)],co)
        p.oval(u+7.2,9,7.2,co,ry=8)
    p.box(-80,-14,160,4,i)
    for sign in (-1,1):
        q=p.at(sign*76,71)
        q.poly([(-10,-13),(10,-13),(7,9),(-7,9)],g,i,2.5)
        q.oval(-7,-18,9,c['leaf']);q.oval(4,-19,9,c['jade'])
        q.oval(0,-28,11,c['sage'])
        if not small:
            q.oval(-5,-24,3,a);q.oval(6,-31,4,g)

def place(p,k,c,small=False):
    if k=='tower':tower(p,c,small)
    elif k=='bridge':bridge(p,c,small)
    elif k=='house':seal_building(p.at(0,18,.52),c)
    elif k=='lane':
        shop(p.at(-4,6,.92),c,small)
        plane_leaf(p.at(-66,45,.88,angle=-12),c['gold'],c['ink'],small)
    elif k=='street':shop(p,c,small)
    elif k=='sail':boat(p.at(0,8,1.9),c,c['sky'],small)

def skyline(p,c,rng,base,width=1000):
    col=mix(c['sky'],c['deep'],.48)
    x=30
    while x<width-55:
        h=rng.randint(13,80);w=min(rng.randint(14,48),width-18-x)
        p.box(x,base-h,w,h,col)
        if rng.random()>.6:
            p.box(x+3,base-h-7,w-5,7,col)
        x+=w+rng.randint(3,13)

def sky(p,c,b,rng,small=False,moon_at=(704,205),radius=140):
    q=p.at(0,0,layer='02 · 天色与日月')
    i,w,a,g=c['ink'],c['cream'],c['color'],c['amber']
    # The skyline, sun and sky are independent inks so they can be edited separately.
    path(q,'M77 606 L77 399 C77 175 252 27 498 27 743 27 925 182 925 394 L925 606 Z',c['sky'])
    path(q,'M99 575 L99 398 C99 182 275 49 498 49 722 49 902 181 902 396 L902 575',
         None,mix(c['sky'],w,.52),3)
    x,y=moon_at
    light=w if b.dark else g if b.sky!='sunset' else '#FFE3AA'
    q.oval(x,y,radius+16,None,light,3.2)
    q.oval(x,y,radius,light)
    if b.dark:
        for dx,dy,size in [(-.47,-.24,.15),(-.2,-.5,.07),(.46,.24,.16),(.30,.46,.08)]:
            q.oval(x+dx*radius,y+dy*radius,radius*size,mix(light,c['amber'],.23))
        for xx,yy,rr in [(316,152,14),(442,95,16),(496,222,14),(172,312,16),(830,328,13),(335,263,6)]:
            if math.hypot(xx-x,yy-y)>radius+27:facet(q,xx,yy,rr,g)
    elif b.sky=='snow':
        for j in range(38):
            xx=rng.randint(166,839)
            q.oval(xx,rng.randint(149,492),rng.randint(2,7),c['cream'])
    for xx,yy,sc in [(126,265,1.2),(598,244,1.1),(711,352,.94),(342,350,.77)]:
        cloud(q,xx,yy,sc,c['cream'] if not b.dark else mix(c['sky'],w,.5))
    if not b.dark and b.hero!='crane':
        for xx,yy,scale in [(340,143,.77),(385,119,.58),(441,132,.44)]:
            bird(q,xx,yy,scale,i)
    if b.has('rain'):
        for j in range(38):
            xx,yy=rng.randint(130,877),rng.randint(210,540)
            q.line([(xx,yy),(xx-9,yy+24)],w,3.3)
    if b.water:
        path(q,'M75 460 L75 410 180 340 252 385 326 353 491 425 727 345 850 375 923 337 923 460 Z',mix(c['sky'],c['deep'],.26))
        skyline(q,c,rng,477)
    else:
        path(q,'M77 578 L77 456 C213 356 341 514 484 464 675 364 889 415 925 459 L925 595 Z',mix(c['sky'],w,.48))

def river(p,c,rng,small=False):
    q=p.at(0,0,layer='02 · 江面和倒影')
    path(q,'M45 461 C286 472 559 447 965 461 L923 502 C977 596 850 748 499 751 176 751 51 652 76 518 Z',c['sea'])
    path(q,'M39 493 C309 511 551 464 956 494 L949 519 C690 505 231 540 54 521 Z',c['deep'])
    for j in range(24 if not small else 12):
        x=rng.randint(124,800);y=rng.randint(477,658)
        q.line([(x,y),(x+rng.randint(18,92),y)],mix(c['sea'],c['cream'],.55),3)
    for j in range(6):
        y=475+j*15
        x=697+(1 if j%2 else -1)*rng.randint(12,41)
        q.line([(x-50+j*5,y),(x+50-j*5,y)],c['amber'],5.8)

def foam(p,c,small=False):
    q=p.at(0,0,layer='05 · 卷浪和白沫')
    i,w,g=c['deep'],c['cream'],c['amber']
    for side in (1,-1):
        z=q.at(500,0,side*.95,.95)
        path(z,'M-461 622 C-391 613 -356 513 -246 514 -180 517 -154 569 -191 598 '
               'C-224 619 -252 589 -232 571 -280 578 -218 685 -46 670 L-91 707 '
               'C-255 725 -375 712 -461 622 Z',i)
        path(z,'M-459 622 C-381 619 -340 519 -252 520 -178 519 -168 584 -193 592 '
               'C-211 600 -233 587 -219 566 -273 553 -281 612 -246 644 '
               'C-303 641 -320 600 -311 582 -354 621 -392 647 -459 622 Z',w)
        path(z,'M-440 645 C-385 649 -362 634 -311 606 -311 659 -200 708 -92 686 '
               'C-118 748 -331 754 -440 645 Z',c['sea'])
        for j in range(3):
            curl(z.at(0,j*14),'M-428 636 C-393 657 -362 656 -332 635 C-303 674 -234 700 -154 691',mix(w,c['sea'],.3),3.5)
        for x,y,r in [(-367,513,9),(-322,487,5),(-262,485,13),(-187,516,7),(-152,585,9)]:
            z.oval(x,y,r,w)
    for x,y,r in [(406,727,101),(543,746,113),(550,715,101),(312,718,68),(715,678,104)]:
        tide(q,x,y,r,w,4)
