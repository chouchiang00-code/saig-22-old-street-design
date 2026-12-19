"""Food and festival motifs in printer's vector primitives."""
from __future__ import annotations
import math
from local_draw import path,curl,leaf,arc,facet
from vector import mix

def noodle(p,c,small=False,hold=False):
    i,w,a,g=c['ink'],c['cream'],c['color'],c['amber']
    # Red-glazed ceramic bowl with scalloped gold and cream bands.
    path(p,'M-34 54 L34 54 30 70 C18 74 -19 74 -30 70 Z',i)
    p.oval(0,66,31,g,ry=4)
    path(p,'M-91 0 L91 0 C86 54 35 65 0 65 -44 65 -82 48 -91 0 Z',a,i,3.3)
    path(p,'M-88 7 C-62 22 62 21 88 7 L86 19 C44 34 -44 34 -86 19 Z',w)
    path(p,'M-74 32 C-20 46 54 38 74 30 45 63 -42 79 -74 32 Z',mix(a,i,.30))
    for j in range(-3,4):
        x=j*19;y=44-j*j*.95
        q=p.at(x,y,.78 if j!=0 else 1,angle=-j*7)
        if j%2:
            facet(q,0,0,8,w)
        else:
            q.oval(0,0,8.8,g)
            if not small:
                q.oval(0,0,5.5,a)
                facet(q,0,0,4,w)
    p.oval(0,0,91,w,i,3.4,ry=19)
    p.oval(0,1,83,mix(c['ochre'],i,.28),ry=13.8)
    # Woven noodles, sauce, spring onions and pickled radish.
    path(p,'M-77 4 C-74 -18 -41 -25 -20 -20 -2 -33 54 -26 68 -9 L78 5 C32 18 -43 16 -77 4 Z',g,c['ochre'],2.3)
    if not small:
        for x,y,z in [(-56,-2,.78),(-37,-7,.86),(-10,-9,1),(19,-10,.89),(45,-4,.92)]:
            q=p.at(x,y,z)
            curl(q,'M-21 3 C-14 -7 -6 6 1 0 18 -16 -6 -16 -11 -4 M-8 10 C6 0 9 14 19 1',c['ochre'],2.4)
            curl(q,'M-15 2 C-5 -7 12 9 21 -7',w,2.4)
    for j,(x,y) in enumerate([(-58,-5),(-35,-15),(-25,3),(40,-11),(53,0),(66,1),(24,5),(-44,5),(-13,-16)]):
        if j%3==0:p.at(x,y,1,angle=17).box(-4,-4,9,8,c['red'],c['rust'],1.5)
        else:p.oval(x,y,3.7,c['sage'],c['leaf'],2.7,ry=3.1)
    if hold:
        # The lifted bundle meets the mouth. Chopsticks approach from the right.
        for j in range(5):
            q=p.at(-12+j*6,0)
            curl(q,'M0 -7 C-13 -23 10 -34 0 -57',c['ochre'],6.8)
            curl(q,'M0 -7 C-13 -23 10 -34 0 -57',g,4.2)
        path(p,'M8 -38 L99 -73 102 -66 9 -34 Z',c['ochre'],i,1.8)
        path(p,'M5 -33 L105 -52 106 -45 6 -29 Z',c['ochre'],i,1.8)
    else:
        path(p,'M-28 -60 L87 -95 90 -88 -26 -55 Z M-28 -52 L94 -77 96 -70 -28 -47 Z',c['ochre'],i,2.1)
        for j in range(6):
            q=p.at(-23+j*6,0)
            curl(q,'M0 -8 C-15 -25 16 -42 0 -50 -6 -60 4 -67 8 -58 L9 -50',c['ochre'],6.8)
            curl(q,'M0 -8 C-15 -25 16 -42 0 -50 -6 -60 4 -67 8 -58 L9 -50',g,4)
        curl(p,'M-59 -21 C-39 -40 -78 -48 -47 -68 M53 -20 C69 -41 36 -40 54 -55',c['cream'],4.4)

def drink(p,c,small=False,tea=False,steam=True):
    i,w,g,a=c['ink'],c['cream'],c['amber'],c['color']
    left=-7
    p.oval(0,59,91,w,i,3.4,ry=15)
    p.oval(0,58,78,None,g,2.7,ry=10)
    p.oval(60,10,30,w,i,3.6,ry=26)
    p.oval(61,10,18,i,ry=15)
    q=p.at(left,0)
    q.oval(0,55,36,i,ry=8)
    path(q,'M-68 -17 L68 -17 C66 33 29 56 0 56 -39 56 -67 30 -68 -17 Z',a,i,3.8)
    path(q,'M-65 0 C-36 11 35 15 65 0 L63 8 C28 20 -26 17 -62 8 Z',g)
    path(q,'M-59 17 C-28 29 38 27 58 17 41 41 22 52 0 53 -34 48 -41 38 -59 17 Z',w)
    for j in range(-2,3):
        z=q.at(j*16,36-2.3*j*j,.7,angle=-j*9)
        if j==0:
            z.oval(0,0,14,a);facet(z,0,0,11,w)
        else:leaf(z,-4,5,17,45,a)
    q.oval(0,-16,68,w,i,3.4,ry=21)
    q.oval(0,-15,59,c['jade'] if tea else '#743E2B',ry=15)
    if tea:
        leaf(q,-12,-10,28,72,c['sage'])
        leaf(q,5,-11,22,113,g)
    else:
        path(q,'M0 -5 C-63 -17 -14 -29 0 -18 20 -29 55 -17 0 -5 Z',mix(g,w,.66))
        path(q,'M0 -8 C-30 -16 -10 -23 0 -15 11 -23 32 -16 0 -8 Z','#9C5634')
        path(q,'M0 -10 C-18 -16 -6 -19 0 -14 10 -21 18 -15 0 -10 Z',w)
    if steam:
        for x in (-25,0,25):
            z=q.at(x,-43,.72 if x else 1)
            curl(z,'M0 0 C13 -19 -18 -26 3 -45',mix(i,c['paper'],.32),4.8)

def bean(p,c):
    p.oval(0,0,20,'#84422B',c['ink'],2.7,ry=13)
    curl(p,'M-18 0 C-3 -13 2 12 17 -1',c['amber'],2.5)

def lantern(p,c,small=False):
    i,w,a,g=c['ink'],c['cream'],c['color'],c['amber']
    p.line([(0,-93),(0,-56)],g,4)
    p.box(-30,-70,60,16,i)
    p.box(-26,-66,52,6,g)
    p.oval(0,-10,76,a,i,4,ry=55)
    for s in (-1,1):
        q=p.at(0,0,s,1)
        path(q,'M35 -59 C71 -47 78 -8 57 22 53 27 45 32 36 36 62 10 61 -37 35 -59 Z',mix(i,a,.54))
        curl(q,'M26 -60 C53 -40 53 19 26 40 M10 -63 C20 -38 20 15 10 42',g,2.2)
    p.oval(0,-11,24,g,i,2.4)
    p.poly([(0,-29),(17,-11),(0,7),(-17,-11)],a)
    facet(p,0,-11,10,w)
    p.box(-29,38,58,14,i)
    p.box(-25,42,50,5,g)
    p.oval(0,58,7,a,i,2)
    path(p,'M-4 64 L5 64 12 96 0 91 -13 96 Z',a,i,2.5)
    if not small:p.line([(0,68),(0,90)],g,2)

def cake(p,c,small=False):
    i,d,g=c['ink'],c['ochre'],c['amber']
    for y in (22,0):
        q=p.at(0,y,1,.75)
        f=g if not y else d
        ring=c['rust'] if not y else i
        for k in range(18):q.at(0,0,1,angle=k*20).oval(0,-75,17,f,ring,3)
        q.oval(0,0,82,f)
    q=p.at(0,0,1,.75)
    for r,stroke,width in [(73,d,3.6),(65,d,3),(29,d,2.7),(20,d,3.3)]:
        q.oval(0,0,r,None,stroke,width)
    for k in range(9):
        l=q.at(0,0,1,angle=k*40)
        path(l,'M0 -30 C-20 -41 -7 -52 0 -62 10 -53 16 -39 0 -30 Z',d)
        if not small:l.oval(0,-45,4,g,ry=9)
    facet(q,0,0,15,d)

def zongzi(p,c,small=False):
    i,w,g,j=c['ink'],c['cream'],c['amber'],c['jade']
    p.oval(0,69,88,i,ry=11)
    path(p,'M-77 63 C-94 49 -29 -86 -4 -91 22 -92 91 26 84 51 81 78 -60 77 -77 63 Z',j,i,4.1)
    path(p,'M-61 -3 C-25 9 16 -5 48 -25 L-16 -78 Z',c['sage'])
    path(p,'M-73 28 C-13 60 44 33 77 20 L81 51 C36 75 -63 80 -77 63 Z',c['leaf'])
    path(p,'M-10 -84 C-35 -9 2 40 54 62 12 25 3 -62 -10 -84 Z',c['sage'])
    for off in (-3,5):
        curl(p.at(0,off),'M-74 26 C-16 14 46 -4 63 -19',g,4.1)
    curl(p,'M-26 -72 C-3 -23 4 16 -9 70',g,4)
    for side in (-1,1):
        q=p.at(-5,8,side,1)
        path(q,'M0 0 C9 -41 62 -26 33 -5 15 6 4 4 0 0 Z',c['red'],i,2.1)
        path(q,'M2 1 C13 7 19 14 28 42 L12 37 1 6 Z',c['red'],i,2.1)
    p.oval(-6,7,10,c['coral'],i,2.1)

def dragonboat(p,c,small=False):
    i,a,g,j,w=c['ink'],c['color'],c['amber'],c['jade'],c['cream']
    path(p,'M-94 2 L43 6 60 -39 85 -26 C72 8 74 38 42 44 L-55 44 Z',a,i,3.3)
    path(p,'M-88 7 L46 11 48 18 -78 16 Z',g)
    for jx in range(-55,46,19):
        arc(p,jx,24,8,0,180,g,3)
        p.at(jx,0).poly([(-2,0),(2,0),(-11,47),(-22,58),(-18,41)],g,i,2)
    p.box(-74,-46,4,55,i)
    p.poly([(-72,-47),(-101,-38),(-72,-29)],a)
    path(p,'M52 -27 L25 -44 42 -47 27 -62 58 -55 56 -78 72 -64 70 -50 L96 -44 98 -31 75 -31 95 -23 78 -15 Z',j,i,2.8)
    p.oval(68,-42,8,w,i,2.3)
    p.oval(71,-42,3,i)
    path(p,'M48 -38 L35 -32 47 -27 32 -17 57 -19 Z',g,i,2)
    p.line([(75,-30),(98,-20),(110,-27)],g,2.8)
    p.oval(-10,-11,24,a,i,3.3,ry=19)
    p.oval(-9,-13,14,g,i,2.5)
    facet(p,-9,-13,11,w)
