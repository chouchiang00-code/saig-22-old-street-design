"""Modular screenprint ornaments and secondary scenes in original vector strokes."""
from __future__ import annotations
import math
from architecture import arch, bird, cloud, dome, lantern, plane_leaf, star
from vector import mix

def sprig(p,leaf,ink,small=False):
    p.draw([('M',0,47),('C',-3,15,-21,-18,16,-50)],None,ink,3)
    for sign,x,y,a in [(-1,-6,25,-54),(1,-5,13,54),(-1,-6,-3,-38),(1,-3,-14,48),(-1,4,-30,-25)]:
        q=p.at(x,y,1,angle=a)
        q.draw([('M',0,0),('C',-17,-11,-12,-25,0,-39),('C',12,-25,17,-11,0,0),('Z',)],leaf)
        if not small:q.line([(0,-3),(0,-30)],ink,1.8)
    p.oval(16,-48,5,leaf)

def cup(p,c,bg,small):
    ink,light,gold=c['ink'],c['paper'],c['gold']
    a=c['color']
    if a==bg:a=light
    p.oval(0,34,47,ink,ry=6)
    p.oval(31,4,14,None,a,5,ry=12)
    p.draw([('M',-36,-10),('L',36,-10),('C',36,16,23,30,0,30),
            ('C',-23,30,-36,16,-36,-10),('Z',)],a)
    p.oval(0,-10,36,light,ry=6)
    p.oval(0,-9,29,ink,ry=3.3)
    if not small:
        for x in (-12,0,12):
            p.draw([('M',x,-22),('C',x+10,-30,x-10,-37,x,-44)],None,ink,2.9)
    star(p,0,10,11,gold)

def boat(p,c,bg,small):
    ink,pale,a=c['ink'],c['paper'],c['color']
    p.poly([(-45,20),(41,20),(25,34),(-31,34)],ink)
    p.poly([(-4,-48),(-4,14),(-37,14)],a if bg!=a else pale)
    p.poly([(3,-34),(36,14),(3,14)],c['gold'])
    if not small:
        p.line([(-47,40),(-15,40)],ink,3)
        p.line([(4,40),(46,40)],a,3)

def petal(p,count,k,a,b,center,small):
    for i in range(count):
        q=p.at(0,0,1,angle=360*i/count)
        width=52/count*(1.24+k*.48)
        q.draw([('M',0,-5),('C',-width,-19,-width*1.7,-39,0,-47),
                ('C',width*1.7,-39,width,-19,0,-5),('Z',)],b if i%2 and k<.63 else a)
        if not small:
            q.line([(0,-16),(0,-30-k*8)],center,1.8)
    p.oval(0,0,12,center)
    p.oval(0,0,5,b)

def window(p,fill,light,accent,bg,small,variant):
    # A fanlight, a pair of casements and a balustrade, all on the same center.
    arch(p,-34,-48,68,89,fill)
    arch(p,-27,-40,54,75,light)
    arch(p,-23,-35,46,61,accent)
    p.box(-24,-12,48,5,fill)
    p.box(-2,-11,4,45,fill)
    for sign in (-1,1):
        p.line([(0,-11),(sign*13,-30)],fill,3)
        if not small:
            p.line([(0,-11),(sign*21,-21)],fill,2.7)
            p.box(sign*13-1,-11,2,37,fill)
    p.box(-42,36,84,6,light)
    p.box(-38,43,76,4,fill)
    p.box(-39,18,78,4,fill)
    for i in range(-3,4):
        p.box(i*12-1.5,21,3,15,fill)
    if not small:
        for i in range(-3,3):
            p.poly([(i*12,29),(i*12+6,22),(i*12+12,29),(i*12+6,36)],None,fill,1.9)
    if variant and not small:
        for x in (-15,0,15):
            p.oval(x,12,6,fill)
            p.oval(x-3,10,3,bg)

def symbol(p,k,c,bg,small,seed,alternate=False):
    primary=c['paper'] if bg in (c['color'],c['ink']) else c['color']
    deep=c['ink'] if bg!=c['ink'] else c['color']
    if bg==c['ink']:deep=c['gold']
    if k=='bagong':
        window(p,deep if alternate else primary,c['paper'] if bg!=c['paper'] else bg,
               c['gold'] if not alternate else c['blue'],bg,small,seed%2)
    elif k=='lane':
        if alternate:
            cup(p,c,bg,small)
        else:
            plane_leaf(p,primary,deep,small)
    elif k=='river':
        boat(p,c,bg,small)
    elif k=='tea':
        if alternate:
            sprig(p.at(0,4,.78),primary,deep,small)
        else:
            cup(p,c,bg,small)
    elif k=='rain':
        if alternate:
            for x,y in [(-24,3),(0,-16),(24,6)]:
                p.draw([('M',x,y-29),('C',x-4,y-14,x-23,y+5,x,y+9),
                        ('C',x+23,y+5,x+4,y-14,x,y-29),('Z',)],primary)
            p.oval(0,31,36,None,deep,3,ry=6)
        else:
            lantern(p,0,48,.5,deep,c['paper'],c['gold'],small)
            star(p,31,5,13,primary)
            star(p,-26,17,7,primary)
    elif k=='cloud':
        cloud(p,-48,25,.46,primary)
        bird(p,-7,-9,1.48,deep)
        bird(p,18,-27,.72,deep)
    else:
        petal(p, (5+seed%3 if k=='flower' else 6+seed%7),
              (seed%100)/100,primary,deep,c['gold'],small)

def scenic(p,k,c,rng,small,seed):
    ink,light,a=c['ink'],c['paper'],c['color']
    q=p.at(0,0,layer='02 · 风景与色面')
    q.oval(725,324,268,c['light'])
    q.oval(725,324,282,None,a,4)
    for i in range(6):
        x,y=rng.choice([(255,388),(822,178),(480,516),(360,458),(1024,315)]),rng.random()
        if i%2:star(q,*x,11+y*14,ink)
    if k in ('river','rain','cloud'):
        q.oval(820,249,142,c['gold'])
        cloud(q,265,298,1.7,light)
        cloud(q,847,224,1.1,light)
        for i in range(7):
            bird(q,390+rng.random()*338,75+rng.random()*114,rng.random()+.3,ink)
        for i in range(7):
            y=458+i*29
            w=rng.randrange(8,130)
            segs=[('M',w,y)]
            for j in range(5):
                x=w+j*189
                segs.append(('C',x+70,y-62,x+118,y+62,x+189,y))
            q.draw(segs,None,[a,ink,c['green'],c['gold']][i%4],13 if i<4 else 8)
        if k=='river':
            boat(q.at(583,369,5.65),c,light,False)
            boat(q.at(203,415,1.85),c,light,True)
            boat(q.at(929,468,2.33),c,light,True)
        elif k=='rain':
            lantern(q,602,589,2.8,ink,light,c['gold'],small)
            for i in range(36):
                x,y=rng.uniform(108,1023),rng.uniform(252,435)
                q.line([(x,y),(x-14,y+22)],ink,3.5)
        else:
            cloud(q,57,461,2,ink)
            cloud(q,470,385,2.48,a)
    else:
        for x,y,s,r in [(340,512,3.25,-64),(808,443,3.42,41),(735,531,2.7,71)]:
            sprig(q.at(x,y,s,angle=r),c['green'],ink,small)
        if k=='tea':
            cup(q.at(566,391,5),c,light,False)
        else:
            petal(q.at(640,319,5.37,angle=seed%36), 5+seed%5 if k=='flower' else 6+seed%7,
                  (seed%90)/95,a,ink,c['gold'],False)
            petal(q.at(318,422,2.94,angle=22), 5+(seed//3)%4,
                  (seed%75)/86,c['gold'],a,light,small)
        for i in range(6):
            x=rng.randrange(109,992); y=rng.randrange(584,657)
            q.line([(x,y),(x+rng.randrange(24,99),y)],ink,5)

def seal_building(p,c):
    """A bolder two-ink abstraction for 60 mm print."""
    ink,light=c['color'],c['paper']
    dome(p.at(0,-202,.55),ink,ink,light,ink,True)
    p.box(-55,-125,110,185,ink)
    p.box(-66,-124,132,9,light)
    p.box(-60,-111,120,5,light)
    for sign in (-1,1):
        q=p.at(0,0,sign,1)
        q.poly([(60,-100),(143,-47),(143,44),(60,60)],ink)
        q.line([(61,-84),(143,-34)],light,6)
        for x in (73,97,121):
            y=-78+(x-60)*.6
            for i in range(3):
                h=(32-(x-73)*.19)
                q.box(x,y+i*h,11,h*.62,light)
    for j in range(3):
        y=-98+j*52
        arch(p,-32,y,64,41,light)
        arch(p,-23,y+7,46,34,ink)
        p.box(-2.8,y+8,5.6,33,light)
        p.box(-40,y+40,80,6,light)
    p.box(-85,61,170,8,ink)
    p.box(-111,74,222,6,ink)
