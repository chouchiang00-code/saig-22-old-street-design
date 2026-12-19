"""Original, stylized architectural drawing. No bitmap, extracted photo or remote resource.
Local view is 1100 x 680. A tapered projection keeps the panel bays consistent.
"""
from __future__ import annotations
import math
import random
from vector import mix

def arch(p,x,y,w,h,color,stroke=None,lw=2,depth=None):
    r=depth if depth!=None else min(w/2,h*.5)
    p.draw([('M',x,y+h),('L',x,y+r),('C',x,y-r*.332,x+w,y-r*.332,x+w,y+r),
            ('L',x+w,y+h),('Z',)],color,stroke,lw)

def wings(p,c,rng,small):
    """Three red masonry levels. Window and stone edges follow the same vanishing lines."""
    ink,light,brick,shade=c['ink'],c['paper'],c['brick'],c['shade']
    for sign,span,steps in [(-1,475,5),(1,380,4)]:
        q=p.at(598+sign*82,0,sign,1,layer='03 · 砖墙与侧翼')
        pale=light if sign<0 else '#E7C59D'
        base=brick if sign<0 else shade
        detail=mix(base,ink,.33)
        glint=mix(base,pale,.38)
        def pix(u,v):
            # u = bay coordinate, v = normalized height measured down the wall.
            s=(u/steps)*1.78/(1+.78*(u/steps))
            return span*s,166+s*154+(439-s*212)*v
        def quad(a,b,d,e,col):
            q.poly([pix(a,b),pix(d,b),pix(d,e),pix(a,e)],col)
        quad(0,0,steps,1,base)
        quad(0,-.05,steps,-.011,ink)
        for y0,y1,col in [(-.017,0,pale),(.015,.037,detail),(.303,.312,pale),
                          (.311,.324,detail),(.637,.646,pale),(.648,.669,detail),
                          (.912,.923,glint),(.923,.976,detail),(.976,1,ink)]:
            quad(0,y0,steps,y1,col)
        if not small:
            for i in range(42):
                u,v=rng.randrange(steps*10)/10,rng.randrange(2,91)/100
                quad(u,v,min(steps,u+.09),v+.009,glint if i%2 else detail)
        for i in range(steps):
            if i in (0,2,steps-1):
                for edge in (.02,.85):
                    quad(i+edge,.04,i+edge+.09,.91,glint)
                    quad(i+edge+.09,.04,i+edge+.115,.91,detail)
            for j in range(3):
                y0=.077+j*.314
                y1=y0+.181
                pair=i<=1 and not small
                for a,b in ((.205,.47),(.54,.80)) if pair else ((.245,.745),):
                    a+=i
                    b+=i
                    quad(a-.036,y0-.012,b+.046,y1+.007,detail)
                    quad(a,y0,b,y1,ink)
                    if not small:
                        pane=mix(c['blue'],ink,rng.choice([.1,.24,.56,.75])) if rng.randrange(6) else c['gold']
                        quad(a+.018,y0+.008,b-.015,y0+.051,pane)
                        quad(a+.018,y0+.065,b-.015,y1-.009,mix(pane,ink,.42))
                        quad(a+.018,y0+.065,(a+b)/2-.008,y1-.009,pane)
                        quad((a+b)/2-.011,y0+.062,(a+b)/2+.012,y1,pale)
                        quad(a,y0+.054,b,y0+.061,pale)
                    elif rng.randrange(4)==1:
                        quad(a+.06,y0+.05,b-.06,y1-.045,c['gold'])
                    quad(a-.046,y0-.022,b+.052,y0-.005,pale)
                    quad(a-.05,y1,b+.05,y1+.012,pale)
                    if j==0 and not small:
                        quad((a+b)/2-.04,y0-.039,(a+b)/2+.04,y0-.012,pale)
                if j<2 and i%2==0:
                    quad(i+.07,y1-.002,i+.935,y1+.024,ink)
                    if not small:
                        quad(i+.024,y1+.003,i+.956,y1+.012,pale)
                        quad(i+.052,y1-.061,i+.944,y1-.051,ink)
                        for k in range(7):
                            u=i+.07+k*.139
                            q.line([pix(u,y1-.06),pix(u,y1)],ink,2)
                        if j==1:
                            for k in range(5):
                                u,v=pix(i+.2+k*.15,y1-.064)
                                q.oval(u,v,5+rng.random()*3,c['green'])
            if not small:
                for j in range(4):
                    quad(i+j*.245,.01,i+j*.245+.11,.034,pale)

def dome(p,ink,patina,pale,dark,small):
    # Roof profile and metal ribs.
    p.draw([('M',-85,144),('C',-85,76,-51,47,-14,34),
            ('L',0,23),('L',14,34),('C',51,47,85,76,85,144),('Z',)],ink)
    p.draw([('M',-79,133),('C',-75,78,-43,51,0,32),
            ('C',-17,74,-13,106,-8,136),('Z',)],patina)
    p.draw([('M',22,44),('C',34,58,53,88,57,133),('L',38,135),
            ('C',38,88,26,60,22,44),('Z',)],dark)
    if not small:
        for t in (-.89,-.55,-.21,.15,.55,.9):
            p.draw([('M',t*7,37),('C',t*65,66,t*78,103,t*82,138)],None,
                   pale if t<0 else patina,3)
        p.line([(-72,113),(72,113)],ink,2)
    p.box(-91,133,182,12,ink)
    p.box(-18,30,36,8,ink)
    p.line([(0,32),(0,7)],ink,4)
    p.oval(0,13,6,ink)

def railing(p,y,ink,pale,small):
    p.draw([('M',-110,y),('C',-51,y+13,51,y+13,110,y),
            ('L',102,y+15),('C',51,y+28,-51,y+28,-102,y+15),('Z',)],ink)
    p.draw([('M',-108,y+1),('C',-51,y+15,51,y+15,108,y+1)],None,pale,5)
    height=24
    p.draw([('M',-104,y-height),('C',-52,y-height+14,52,y-height+14,104,y-height)],None,ink,5)
    for k in range(-6 if not small else -4,7 if not small else 5):
        x=k*(17 if not small else 25)
        base=y+10*(1-(x/104)**2)
        p.line([(x,base-height),(x,base-2)],ink,2.8)
        if not small and k<6:
            p.poly([(x+8,base-21),(x+14,base-12),(x+8,base-4),(x+2,base-12)],None,ink,1.8)

def tower(p,c,rng,small=False):
    ink,pale,brick,shade=c['ink'],c['paper'],c['brick'],c['shade']
    q=p.at(598,0,layer='04 · 转角与穹顶')
    dome(q,c['shade'],c['brick'],pale,mix(ink,c['shade'],.80),small)
    q.box(-94,145,188,460,brick)
    q.box(34,146,60,446,shade)
    q.box(-94,145,28,458,'#DE7046')
    if not small:
        for i in range(54):
            x,y=rng.randrange(-90,74),rng.randrange(178,576)
            q.box(x,y,14,3,mix(shade,pale,.22) if x>36 else mix(brick,pale,.24))
    q.box(-103,144,206,13,pale)
    q.box(-98,157,196,8,shade)
    q.box(-100,165,200,5,pale)
    q.box(-97,171,194,8,shade)
    if not small:
        for i in range(-87,88,17):
            q.box(i-4,155,8,10,pale)
    for sign in (-1,1):
        for y in (181,317,455):
            x=sign*82
            q.box(x-8,y,16,125,pale)
            q.box(x+4,y,6,125,'#D5AC80')
            q.box(x-12,y-6,24,12,pale)
            q.box(x-11,y+115,22,11,pale)
            if not small:
                for t in range(4):
                    q.box(x-8,y+22+t*23,18,2,'#C39A79')
    for j in range(2):
        y=j*132
        arch(q,-57,183+y,114,106,pale)
        arch(q,-49,192+y,98,97,ink)
        if not small:
            arch(q,-41,200+y,82,83,c['blue'] if j==0 else c['gold'])
            q.draw([('M',-42,238+y),('L',41,213+y),('L',41,281+y),('L',-42,281+y),('Z',)],
                   mix(ink,c['blue'],.20) if j==0 else mix(ink,c['blue'],.4))
            for k in (-1,0,1):
                q.line([(k*22,212+y),(k*22,283+y)],ink,5)
            q.line([(-43,234+y),(43,234+y)],ink,6)
            q.line([(0,212+y),(0,198+y)],pale,3)
            q.line([(-45,236+y),(45,236+y)],pale,3)
            q.box(-9,176+y,18,19,pale)
        else:
            q.box(-17,217+y,34,62,c['gold'])
        railing(q,283+y,ink,pale,small)
        if not small and j==1:
            for k in range(-5,6):
                q.oval(k*17,387+rng.randrange(0,9),rng.randrange(10,15),c['green'] if k%3 else '#77945C')
    arch(q,-65,450,130,156,pale)
    arch(q,-54,462,108,144,ink)
    if not small:
        arch(q,-46,474,92,130,shade)
        q.box(-45,510,90,96,ink)
        for i in range(-2,3):
            a=math.radians(-90+i*35)
            q.line([(0,515),(41*math.cos(a),515+41*math.sin(a))],pale,3)
        q.line([(-52,515),(52,515)],ink,8)
        for i in (-1,1):
            x=i*22
            q.box(x-18,524,36,70,c['gold'])
            q.poly([(x-18,561),(x+18,534),(x+18,594),(x-18,594)],mix(shade,ink,.6))
            q.line([(x,524),(x,596)],ink,3)
            q.line([(x-17,544),(x+17,544)],ink,3)
    else:
        q.box(-22,520,44,83,c['gold'])
    for i in range(4):
        q.box(-90-14*i,599+i*10,180+28*i,11,ink)
        q.box(-90-14*i,599+i*10,180+28*i,5,pale)

def star(p,x,y,r,color):
    p.poly([(x,y-r),(x+r*.24,y-r*.25),(x+r*.7,y),(x+r*.24,y+r*.25),
            (x,y+r),(x-r*.24,y+r*.25),(x-r*.7,y),(x-r*.24,y-r*.25)],color)

def bird(p,x,y,s,col):
    q=p.at(x,y,s)
    q.draw([('M',-20,-5),('C',-14,-8,-5,-7,1,0),('C',5,-8,13,-11,24,-11),
            ('C',14,-7,7,-1,3,5),('L',-1,6),('C',-5,1,-12,-2,-20,-5),('Z',)],col)

def cloud(p,x,y,s,col):
    q=p.at(x,y,s)
    q.draw([('M',0,0),('L',28,-7),('C',28,-21,44,-24,55,-21),
           ('C',66,-50,108,-40,111,-19),('C',124,-26,142,-20,143,-9),
           ('L',188,-5),('L',209,0),('Z',)],col)

def plane_leaf(p,fill,ink,small=False):
    p.poly([(0,50),(-6,25),(-30,29),(-25,21),(-47,6),(-35,4),
            (-39,-10),(-19,-6),(-20,-22),(-10,-17),(0,-48),
            (10,-17),(20,-22),(19,-6),(39,-10),(35,4),(47,6),
            (25,21),(30,29),(6,25)],fill)
    if not small:
        p.line([(0,-27),(0,35)],ink,3)
        for sign in (-1,1):
            p.line([(0,16),(sign*29,2)],ink,3)

def tree(p,x,y,s,c,rng,small=False):
    q=p.at(x,y,s)
    ink=c['ink']
    green=c['green']
    shading=mix(green,ink,.5)
    sunny=mix(green,c['gold'],.46)
    for dx,dy,sz in [(-52,-167,62),(45,-178,68),(-11,-237,75),(55,-221,49),(-60,-211,52)]:
        q.oval(dx,dy,sz,shading)
        q.oval(dx-6,dy-16,sz*.83,green)
        if not small:
            for i in range(6):
                xx=dx+rng.uniform(-.7,.7)*sz
                yy=dy+rng.uniform(-.78,.14)*sz
                q.oval(xx,yy,sz*.22,rng.choice([green,sunny,green]))
    q.poly([(-13,0),(-6,-90),(-39,-148),(-79,-175),(-39,-164),
            (-65,-213),(-23,-159),(-2,-130),(5,-227),(12,-153),(47,-183),
            (73,-229),(59,-179),(94,-189),(51,-165),(10,-119),(12,0)],ink)
    if not small:
        q.line([(-5,-9),(-1,-92),(-13,-126)],'#BB9256',4)
        for i in range(10):
            a=rng.random()*6.28
            q.oval(89*math.cos(a),-225+57*math.sin(a),rng.randrange(9,19),
                   rng.choice([sunny,green,shading]))

def lantern(p,x,y,s,ink,pale,light,small=False):
    q=p.at(x,y,s)
    q.poly([(-9,0),(9,0),(5,-25),(3,-131),(-3,-131),(-5,-25)],ink)
    q.box(-12,-5,24,5,ink)
    q.box(-8,-113,16,6,ink)
    q.oval(0,-129,9,ink)
    q.poly([(-10,-132),(10,-132),(17,-167),(-17,-167)],ink)
    q.poly([(-6,-136),(6,-136),(11,-162),(-11,-162)],light)
    q.poly([(-22,-166),(22,-166),(0,-185)],ink)
    q.oval(0,-186,4,ink)
    if not small:q.line([(0,-137),(0,-160)],ink,2.5)

def mansion(p,c,rng,small=False):
    ink,pale=c['ink'],c['paper']
    q=p.at(0,0,layer='02 · 天际与街道')
    # Sky and offset low sun; the upper left remains free for the title.
    q.oval(786,183,148,c['gold'])
    q.oval(786,183,162,None,c['gold'],2.8)
    for x,y,s in [(678,145,.94),(858,212,1.08),(273,257,1)]:
        cloud(q,x,y,s,mix(pale,'#FFFFFF',.48))
    bird(q,413,114,1.05,ink)
    bird(q,460,68,.73,ink)
    bird(q,977,102,.89,ink)
    q.poly([(2,545),(1098,545),(968,603),(833,612),(730,653),(120,625)],mix(pale,'#F1AD58',.43))
    q.poly([(8,540),(1080,539),(918,581),(728,627),(232,652),(397,620)],ink)
    if not small:
        for x,y,w in [(42,608,109),(57,632,198),(787,623,101),(767,653,60),(810,639,162),(293,664,303),(181,619,116)]:
            q.box(x,y,w,4,c['shade'])
    wings(p,c,rng,small)
    tower(p,c,rng,small)
    q=p.at(0,0,layer='05 · 树影与街灯')
    tree(q,1025,575,.61,c,rng,small)
    tree(q,110,561,.79,c,rng,small)
    tree(q,188,572,.46,c,rng,small)
    if not small:
        for x,y,s in [(354,595,.89),(884,599,1.51),(975,571,.63)]:
            lantern(q,x,y,s,ink,pale,c['gold'])
        for x,y,r in [(30,541,23),(81,548,31),(251,555,28),(272,559,14),(988,548,37),(1053,547,26)]:
            q.oval(x,y,r,ink)
            q.oval(x-2,y-r*.4,r*.7,c['green'])
    else:
        lantern(q,879,593,1.3,ink,pale,c['gold'],True)

def street(p,c,rng,small=False):
    """An original lane composition with converging pavement, awnings and foliage."""
    ink,light,accent,gold=c['ink'],c['paper'],c['color'],c['gold']
    q=p.at(0,0,layer='02 · 街巷上空')
    q.oval(650,278,151,mix(c['blue'],light,.22))
    q.oval(633,279,92,gold)
    cloud(q,635,220,.84,light)
    cloud(q,400,296,1,light)
    bird(q,532,203,.8,ink)
    bird(q,563,176,1,ink)
    q.poly([(14,663),(556,386),(1088,663)],mix(light,gold,.34))
    for i in range(5):
        x0=40+250*i
        q.line([(x0,655),(555+(x0-555)*.1,443)],mix(light,c['shade'],.36),2)
    for i in range(1,8):
        t=(i/8)**2
        q.line([(525-390*t,436+210*t),(580+400*t,436+210*t)],mix(light,c['shade'],.46),2.3)
    q=p.at(0,0,layer='03 · 沿街铺面与遮阳棚')
    for sign in (-1,1):
        r=q.at(550,0,sign,1)
        for i in range(4):
            a,b=[18,75,156,282,529][i:i+2]
            wall=[c['brick'],mix(light,c['brick'],.4),c['shade'],c['brick']][(i+(1 if sign==1 else 0))%4]
            def pt(u,v):
                x=a+(b-a)*u
                roof=(396-.55*x if sign>0 else 393-.30*x)-(3-i)*10
                base=427+.31*x
                return x,roof+(base-roof)*v
            def block(l,t,u,d,col):
                r.poly([pt(l,t),pt(u,t),pt(u,d),pt(l,d)],col)
            block(0,0,1,1,wall)
            block(0,.01,1,.048,ink)
            block(0,.06,1,.09,light)
            block(0,.49,1,.514,light)
            block(.06,.56,.95,.96,ink)
            for k in range(3):
                x=k*.30+.057
                block(x,.17,x+.226,.42,light)
                block(x+.034,.20,x+.19,.404,ink)
                if not small and i>1:block(x+.069,.24,x+.10,.376,c['blue'])
                block(x+.04,.66,x+.22,.93,c['blue'] if i%2 else gold)
                block(x+.04,.86,x+.22,.93,c['shade'])
            for k in range(9):
                x=k/9
                l1,y1=pt(x,.492);l2,y2=pt(x+1/9,.492)
                l3,y3=pt(x+1/9,.64);l4,y4=pt(x,.64)
                ext=-(b-a)*.077
                r.poly([(l1,y1),(l2,y2),(l3+ext,y3),(l4+ext,y4)],light if k%2 else accent)
            block(0,.975,1,1,ink)
        r.poly([(15,439),(532,596),(532,638),(18,449)],ink)
        r.line([(116,482),(513,622)],light,4)
    q=p.at(0,0,layer='04 · 梧桐与步道')
    for x,y,s in [(440,467,.53),(700,477,.82),(307,535,.93),(860,548,1.63),(149,594,1.18)]:
        tree(q,x,y,s,c,rng,small)
    for x,y,s in [(489,457,.41),(655,471,.5),(392,517,.92),(803,567,1.55),(224,626,2.07)]:
        lantern(q,x,y,s,ink,light,gold,small)
    for x,y,s,t in [(700,607,.42,-33),(330,639,.6,55),(625,531,.23,42),(82,637,.28,-68)]:
        plane_leaf(q.at(x,y,s,angle=t),accent,ink,small)
