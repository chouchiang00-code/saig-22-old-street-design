"""Hand-drawn botanical plates. Centre (0,0) and about 200 units across."""
from __future__ import annotations
import math
from local_draw import path,curl,leaf
from vector import mix

def flower(p,c,kind='cherry',small=False):
    i,w,g=c['ink'],c['cream'],c['amber']
    if kind=='osmanthus':
        core=c['ochre'];shade='#F8A12A';face='#FFCE53';n=4
    elif kind=='plum':
        core=c['rust'];shade='#B93238';face=c['coral'];n=5
    else:
        core=mix('#AB3457',c['color'],.19);shade=c['pink'];face=mix(w,c['pink'],.44);n=5
    for k in range(n):
        q=p.at(0,0,1,angle=360*k/n)
        spec=('M-2 6 C-24 -4 -65 -50 -37 -86 -26 -100 -10 -100 0 -81 '
              '9 -101 24 -101 38 -85 64 -51 30 -6 4 6 Z' if kind=='cherry' else
              'M0 4 C-24 1 -64 -49 -32 -82 -12 -104 13 -104 33 -82 64 -48 24 2 0 4 Z')
        path(q,spec,face if k%2==0 else mix(face,shade,.18),core,2 if not small else 2.8)
        if not small:
            path(q,'M-4 2 C-31 -14 -40 -43 -29 -63 -26 -39 -18 -25 -7 -16 L-5 -42 4 -12 16 -35 9 -2 Z',shade)
            q.line([(1,-19),(0,-50)],core,2.3)
    p.oval(0,0,16,core)
    for k in range(5 if small else 11):
        q=p.at(0,0,1,angle=(72 if small else 360/11)*k+22)
        off=-26 if k%2 else -33
        if not small:q.line([(0,-8),(3,off)],core,2.3)
        q.oval(3,off,5.5 if not small else 6,g,core,1.6 if not small else 2.6)
    p.oval(0,0,8,g)

def fallen(p,x,y,r,angle,f):
    path(p.at(x,y,r/30,angle=angle),'M0 0 C-12 -8 -13 -27 -5 -30 L0 -25 6 -30 C17 -19 9 -7 0 0 Z',f)

def twig(p,c,kind='cherry',small=False):
    i,b,green,pale=c['ink'],c['ochre'],c['leaf'],c['sage']
    bark=mix(b,i,.70)
    path(p,'M-99 69 C-85 57 -54 44 -41 16 -12 -9 23 -26 44 -35 L80 -67 58 -39 92 -48 47 -29 C16 -14 5 3 -24 14 L-39 29 -44 47 -80 76 Z',bark)
    path(p,'M-56 48 L-49 12 -67 -23 -60 -17 -48 3 -33 -49 -39 -10 -36 21 Z',bark)
    curl(p,'M-17 11 C12 1 39 23 70 11 M48 15 L72 31 M11 -14 L21 -58',bark,4)
    if not small:
        curl(p,'M-89 66 L-52 43 -39 22 M-29 12 L-5 -6 23 -18',b,2.4)
    for x,y,r,a in [(-43,-2,63,-50),(-34,-30,50,-15),(1,-4,56,-37),(25,-23,43,21),(50,-34,44,66),(45,14,54,55),(31,12,60,140),(-25,25,49,128),(-53,51,49,144)]:
        leaf(p,x,y,r,a,pale if a%2 else green,None if small else c['paper'])
    if kind=='osmanthus':
        for x,y in [(-43,8),(7,-25),(55,11),(58,-53),(-9,47)]:
            for j in range(3 if small else 5):
                k=math.pi*2*j/(3 if small else 5)
                flower(p.at(x+17*math.sin(k),y+17*math.cos(k),.139 if not small else .168,angle=35*j),c,kind,True)
        return
    for x,y,s,a in [(-63,-26,.25,18),(-30,-49,.36,26),(16,-44,.39,11),(65,-49,.24,50),
                    (64,13,.32,15),(5,16,.49,24),(-49,29,.34,5)]:
        if small and s<.3:continue
        flower(p.at(x,y,s,angle=a),c,kind,small or s<.26)
    for x,y in [(-79,-12),(36,41),(-24,58),(92,-14)]:
        p.oval(x,y,6,c['red'] if kind=='plum' else c['pink'],bark,1.5,ry=8)

def pad(p,c,small=False):
    leafc=c['jade'];vein=mix(c['sage'],c['amber'],.16)
    path(p,'M0 0 L-92 -26 C-67 -62 84 -60 99 -9 118 50 -68 62 -95 18 L-100 3 Z',leafc,c['leaf'],2.7)
    path(p,'M0 0 L-91 -26 C-65 -50 -12 -51 20 -45 L0 0',c['sage'])
    if not small:
        for a in range(-60,239,42):
            x,y=math.cos(math.radians(a))*82,math.sin(math.radians(a))*34
            if x<-63:continue
            p.draw([('M',0,0),('C',x*.42,y*.66,x*.76,y*.47,x,y)],None,vein,1.85)
    p.oval(0,0,5,c['amber'],ry=3.4)
    for x,y,r in [(36,20,8),(53,10,4),(-42,-23,5)]:
        p.oval(x,y,r,c['leaf'],ry=r*.65)
        p.oval(x-1,y-2,r*.76,c['milk'],ry=r*.54)

def lotus(p,c,small=False):
    rim=mix('#933B58',c['color'],.2)
    for angle,rise,shade in [(-73,1,.75),(73,1,.75),(-42,1,.53),(42,1,.53),(0,1.08,.34),
                              (-59,.9,.58),(59,.9,.58),(-27,.8,.26),(27,.8,.26),(0,.68,.18)]:
        q=p.at(0,22 if rise>=1 else 34,rise,angle=angle)
        f=mix(c['cream'],c['pink'],shade)
        path(q,'M0 1 C-34 -10 -39 -44 -15 -77 L0 -98 C4 -80 33 -63 29 -31 27 -12 12 -3 0 1 Z',f,rim,2.1)
        path(q,'M0 -97 C2 -85 11 -78 19 -64 L4 -71 1 -60 -6 -74 -16 -73 Z',c['pink'])
        if not small:curl(q,'M-9 -14 C-18 -33 -13 -53 -4 -78 M1 -9 C12 -33 6 -53 3 -61',c['pink'],1.9)
    p.oval(0,30,31,c['amber'],c['ochre'],2,ry=10)
    if not small:
        for k in range(-3,4):
            p.oval(k*8,30+(k%2)*5,2.3,rim)
    for z in (-1,1):
        q=p.at(0,0,z,1)
        path(q,'M-2 45 C36 7 69 30 94 11 74 51 46 64 -2 45 Z',c['pink'],rim,2)
        path(q,'M-4 46 C22 27 37 39 59 33 44 46 22 51 -4 46 Z',c['cream'])

def lotus_group(p,c,small=False):
    pad(p.at(-26,48,.76),c,small)
    pad(p.at(53,29,.47),c,small)
    curl(p,'M42 41 C71 10 50 -20 64 -37 M-24 33 L-19 2',c['leaf'],3.7)
    q=p.at(65,-40,.48,angle=12)
    path(q,'M0 14 C-41 -11 -25 -44 0 -76 31 -36 33 -8 0 14 Z',c['pink'],c['rust'],3.8)
    path(q,'M0 15 L-29 -19 1 1 25 -14 Z',c['jade'])
    lotus(p.at(-20,-23,.84),c,small)

def bamboo(p,c,small=False):
    i,d,g,l=c['ink'],c['leaf'],c['jade'],c['sage']
    for x,y,angle,r in [(-44,2,-13,.75),(-4,1,6,.91),(32,2,15,.64)]:
        q=p.at(x,y,r,angle=angle)
        for y0 in (-87,-22,43):
            path(q.at(0,y0),'M-9 0 C-7 17 -7 34 -9 64 L10 64 C8 42 7 20 10 0 Z',g,d,2)
            q.box(-4,y0+3,3.7,57,l)
            q.oval(0,y0,12,d,ry=4)
            q.oval(0,y0-1,11,l,ry=2)
    for x,y,sign in [(-8,45,-1),(1,-13,1),(-47,-18,-1),(26,37,1)]:
        q=p.at(x,y,sign,1)
        curl(q,'M0 0 C9 -23 32 -27 60 -40 M24 -23 L27 -44',d,3.1)
        for k,(xx,yy,ln,a) in enumerate([(17,-17,70,103),(24,-23,48,12),(38,-30,58,132),(41,-32,52,57),(55,-39,53,100),(24,-45,39,10)]):
            if small and k in (2,5):continue
            leaf(q,xx,yy,ln,a,(l,g,d)[k%3],None if small else c['paper'])

def plane(p,c,small=False):
    i,a,g,d=c['rust'],c['amber'],c['ochre'],c['coral']
    points=[(0,-100),(14,-67),(23,-73),(23,-46),(39,-57),(33,-23),(42,-12),
            (60,-34),(85,-27),(91,-42),(91,-17),(86,-3),(101,2),(61,27),
            (70,42),(29,39),(25,50),(8,49),(4,82),(-2,92),(-4,50),
            (-26,51),(-33,37),(-79,41),(-65,26),(-100,0),(-82,-5),(-91,-31),
            (-75,-27),(-63,-36),(-38,-14),(-29,-24),(-37,-59),(-20,-46),(-21,-70),(-13,-65)]
    p.poly(points,a,i,2.7)
    p.poly([(0,32),(0,-99),(14,-67),(23,-73),(23,-46),(39,-57),(33,-23),(42,-12)],d)
    p.poly([(0,31),(86,-3),(101,2),(61,27),(70,42),(29,39)],g)
    p.poly([(0,31),(-68,21),(-100,0),(-82,-5),(-91,-31),(-75,-27),(-63,-36)],d)
    p.line([(0,81),(0,-78)],i,3.6)
    for sign in (-1,1):
        q=p.at(0,0,sign,1)
        q.line([(0,32),(35,8),(78,-17)],i,3.2)
        if not small:
            q.line([(0,32),(47,32)],i,2.1)
            q.line([(0,-5),(22,-43)],i,2.2)
            q.line([(34,8),(50,-13)],i,2.1)
            q.line([(49,3),(68,8)],i,1.8)
            q.line([(0,8),(19,-11)],i,1.8)
