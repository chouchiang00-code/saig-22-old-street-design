"""Decorative repeats and a fan plate. These are not crops of the poster."""
from __future__ import annotations
import math
from local_draw import path,curl,leaf,facet,arc,tide
from local_brief import NATURE,LIVING,LAND,TABLE,LABEL
from local_scenes import symbol,vignette,PETS
from local_animals import pet
from local_nature import flower,fallen
from local_food import bean
from vector import mix

def _inlay(p,c,lead,small):
    i,g,w=c['ink'],c['amber'],c['cream']
    if lead=='coffee':bean(p.at(0,0,1.8,angle=-30),c)
    elif lead in ('cherry','plum','osmanthus'):flower(p.at(0,0,.46),c,lead,True)
    elif lead in ('porpoise','koi','bridge','boat','sail','crane'):
        for y in (-18,0,18):tide(p,0,y,54,i,6)
    elif lead in PETS:
        p.oval(0,12,26,i,ry=19)
        for x,y in [(-30,-7),(-12,-23),(12,-23),(30,-7)]:p.oval(x,y,8.5,i,ry=12)
    else:
        for k in range(4):
            q=p.at(0,0,1,angle=90*k);leaf(q,0,0,48,0,i)
        p.oval(0,0,6,g)

def blocks(p,c,b,rng,small,variant,ratio):
    i,g,w,a=c['ink'],c['amber'],c['cream'],c['color']
    nx=3 if ratio>1.29 else 2
    ny=3 if ratio<.91 else 2
    width=nx*300
    height=ny*300
    base=p.at(0,0,layer='02 · 连续花砖底纹')
    base.box(-18,-18,width+36,height+36,i)
    base.box(-10,-10,width+20,height+20,g)
    base.box(-6,-6,width+12,height+12,i)
    others=[k for k in b.motifs[1:] if k not in ('rain',)]
    if not others:others=[None]
    layout=[b.hero,*others]
    for y in range(ny):
        for x in range(nx):
            alternate=(x+y+variant)%2
            k=others[((x+y*nx)//2)%len(others)] if alternate else b.hero
            if len(layout)>3:k=layout[(x+y*nx+variant)%len(layout)]
            q=p.at(x*300+150,y*300+150,layer=f'03 · 花砖 {y+1}-{x+1}')
            f1=a if not alternate else c['jade'] if not b.dark else c['night']
            f2=mix(c['paper'],a,.13) if alternate else c['cream']
            q.box(-148,-148,296,296,f1)
            for side in range(4):
                z=q.at(0,0,1,angle=90*side)
                path(z,'M-148 -148 L-52 -148 -98 -118 -112 -80 -148 -58 Z',i)
                curl(z,'M-136 -64 C-105 -81 -145 -126 -78 -138',g,3.8)
                facet(z,-121,-121,15,w)
            # Quatrefoils from eight touching arcs.
            outline=('M0 -135 C37 -135 48 -116 61 -100 88 -98 101 -88 103 -60 '
                     'C127 -43 137 -27 137 0 137 28 126 49 103 59 '
                     'C102 83 88 100 61 103 47 126 30 135 0 135 '
                     'C-33 135 -50 124 -61 102 -87 100 -101 83 -102 60 '
                     'C-130 45 -137 23 -137 0 -137 -35 -122 -52 -103 -61 '
                     'C-100 -87 -85 -100 -60 -102 -48 -126 -33 -135 0 -135 Z')
            path(q,outline,f2,g,5.2)
            path(q.at(0,0,.934),outline,None,f1,2.8)
            if k is None:
                _inlay(q.at(0,0,1.72),c,b.hero,small)
                for a0 in (-1,1):facet(q,84*a0,0,12,c['ochre'])
            else:
                scale=.86 if k=='rabbit' else .94 if k in PETS else .89 if k in {'crane','bamboo'} else 1.02
                # Rotate fish in opposing pairs; keep portraits and buildings upright.
                angle=18*(-1 if x%2 else 1) if k in {'plane','koi','cherry','plum','osmanthus','porpoise'} else 0
                vignette(q,k,c,b,0,3 if k in PETS else 0,scale,angle,small=True,mini=True,mirror=bool(x%2))
    joints=p.at(0,0,layer='04 · 交织角花')
    for x in range(1,nx):
        for y in range(1,ny):
            q=joints.at(300*x,300*y)
            q.poly([(0,-48),(48,0),(0,48),(-48,0)],g,i,4)
            q.poly([(0,-34),(34,0),(0,34),(-34,0)],a)
            facet(q,0,0,23,w)

def fan(p,c,b,rng,small,variant):
    # Radiating ribs, a folded paper fan, central cut-paper ornament and a knotted tassel.
    i,w,g,a=c['ink'],c['cream'],c['amber'],c['color']
    if variant%3:
        p=p.at(0,0,1,angle=7 if variant%3==1 else -7)
    cx,cy=500,602
    base=p.at(cx,cy,layer='02 · 折扇骨架')
    def uv(r,angle):
        theta=math.radians(angle)
        return r*math.sin(theta),-r*math.cos(theta)
    for j in range(15):
        ang=-60+j*120/14
        base.line([uv(-31,ang),uv(543,ang)],g,9 if j in (0,14) else 6.8)
    points=[uv(552,-60+j) for j in range(121)]+[uv(142,60-j*2) for j in range(61)]
    base.poly(points,c['paper'],g,7.4)
    for j in range(14):
        u=-60+j*120/14;v=u+120/14
        base.poly([uv(148,u),uv(545,u),uv(545,v),uv(148,v)],
                  mix(w,a,.12) if j%2 else c['paper'])
    for r,col,wide in [(541,a,10),(523,i,4),(163,a,11),(180,i,4)]:
        arc(base,0,0,r,210,330,col,wide)
    for side in (-1,1):
        base.line([uv(-48,side*60),uv(568,side*60)],g,14)
        base.line([uv(151,side*58),uv(543,side*58)],a,6.4)
    for j in range(27):
        ang=-56+j*112/26
        x,y=uv(498,ang)
        facet(base.at(x,y,1,angle=ang),0,0,11 if j%2 else 17,c['rust'])
    # Two secondary subjects on the side leaves; centre is a separately redrawn symbol.
    extras=[k for k in b.motifs[1:] if k!='rain']
    if variant%2:extras.reverse()
    for j,side in enumerate((-1,1)):
        q=p.at(cx+side*290,313,1,angle=side*29,layer='03 · 扇侧图纹')
        q.oval(0,0,77,w,a,4)
        for sign in (-1,1):
            side_leaf=q.at(0,0,sign,1)
            leaf(side_leaf,28,77,51,47,c['jade'])
            leaf(side_leaf,22,-80,37,123,c['red'])
        key=extras[j%len(extras)] if extras else None
        if key:
            size=.60 if key in ('rabbit','bamboo','noodle','koi','crane','street') else .69
            vignette(q,key,c,b,0,0,size,small=True,mini=True,mirror=bool(j))
        else:_inlay(q.at(0,0,1.24),c,b.hero,True)
    disc=p.at(cx,286,layer='04 · 团花扇心')
    disc.oval(0,0,203,c['paper'],i,5)
    disc.oval(0,0,189,mix(g,w,.57),a,5)
    for k in range(16):disc.at(0,0,1,angle=k*22.5).oval(0,-173,4,c['rust'])
    primary=disc.at(0,0,1.46 if b.hero in ('bamboo','rabbit','crane') else 1.64)
    symbol(primary,b.hero,c,b,small=small,mini=b.hero in PETS)
    q=p.at(500,602,layer='05 · 流苏与铆钉')
    q.oval(0,0,29,g,i,6)
    q.oval(0,0,15,a)
    q.oval(3,-2,6,w)
    curl(q,'M17 16 C54 50 131 -16 177 12 237 51 295 2 339 -36',g,6.4)
    curl(q,'M17 17 C71 3 96 94 178 45 213 24 220 15 255 11',g,4.1)
    q.oval(340,-38,15,a,g,5.8)
    path(q,'M354 -45 C371 -57 405 -53 461 -36 L453 -14 455 3 C394 -21 379 -12 352 -26 Z',a,g,4)
    curl(q,'M366 -41 C406 -42 421 -31 456 -27 M363 -33 C405 -34 425 -21 454 -15',g,3.6)
    for side in (-1,1):
        for x,y,r in [(367,161,32),(309,124,11),(440,214,14),(369,488,12)]:
            facet(p.at(0,0,layer='05 · 星芒'),cx+side*x,y,r,w if r<20 else g)
