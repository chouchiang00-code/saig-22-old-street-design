"""Complete illustrated scenes, alternating textile blocks, and folding fan designs."""
from __future__ import annotations
import math
from architecture import mansion,street,bird
from local_draw import path,curl,leaf,facet,arc,tide
from local_brief import NATURE,LIVING,LAND,TABLE,LABEL
from local_animals import pet,paw,porpoise,koi,crane
from local_food import noodle,drink,bean,cake,zongzi,dragonboat,lantern
from local_nature import lotus_group,lotus,pad,twig,fallen,plane,flower,bamboo
from local_places import place,river,foam,sky
from vector import mix

PETS={'cat','dog','rabbit','panda'}

def symbol(p,k,c,b,small=False,mini=False):
    if k in PETS:pet(p,c,b,small,bust=mini,kind=k)
    elif k=='koi':koi(p,c,small)
    elif k=='crane':crane(p,c,small)
    elif k=='porpoise':porpoise(p,c,small)
    elif k=='bamboo':bamboo(p,c,small)
    elif k=='lotus':(lotus if mini else lotus_group)(p,c,small)
    elif k=='plane':plane(p,c,small)
    elif k in {'cherry','plum','osmanthus'}:(flower if mini else twig)(p,c,k,small)
    elif k in {'tea','coffee'}:drink(p,c,small,k=='tea')
    elif k=='dumpling':zongzi(p,c,small)
    elif k=='noodle':noodle(p,c,small)
    elif k=='cake':cake(p,c,small)
    elif k=='lantern':lantern(p,c,small)
    elif k=='boat':dragonboat(p,c,small)
    elif k=='moon':
        p.oval(0,0,82,c['amber'],c['ochre'],3)
        p.oval(19,-19,60,c['cream'])
        for x,y,r in [(59,38,18),(34,73,10),(-45,-26,9)]:facet(p,x,y,r,c['red'])
    elif k=='rain':
        for x,y in [(-49,-27),(0,23),(51,-36)]:
            path(p.at(x,y),'M0 -40 C56 21 29 38 0 38 -29 38 -56 21 0 -40 Z',c['sea'],c['ink'],3)
            p.oval(x-11,y+7,6,c['cream'])
    else:place(p,k,c,small)

def vignette(p,k,c,b,x,y,s,angle=0,small=False,mini=False,mirror=False,layer=None):
    v=p.at(x,y,-s if mirror else s,s,angle=angle,layer=layer)
    symbol(v,k,c,b,small,mini)

def _food_pair(p,c,b,food,small):
    pet(p,c,b,small,table=True)
    if food=='noodle':noodle(p.at(0,53,.79),c,small,True)
    elif food in ('coffee','tea'):drink(p.at(0,62,.68),c,small,food=='tea',False)
    else:symbol(p.at(0,62,.51),food,c,b,small)
    for z in (-1,1):
        paw(p.at(58*z,54,.84,angle=-z*25),c,c['ink'] if b.hero=='panda' else c['cream'],small)

def _branches(p,c,b,k,small):
    q=p.at(0,0,layer='03 · '+LABEL[k]+'枝叶')
    if k in ('cherry','plum','osmanthus'):
        twig(q.at(194,130,2.1,angle=19),c,k,small)
        for x,y,s,a in [(364,258,44,65),(79,366,30,103),(820,371,46,11),(911,435,32,45),(805,575,33,145)]:
            fallen(q,x,y,s,a,c['pink'] if k=='cherry' else c['coral'] if k=='plum' else c['amber'])
    elif k=='bamboo':
        bamboo(q.at(186,320,2.21,angle=-4),c,small)
        bamboo(q.at(810,398,1.98,angle=16),c,True)
    elif k=='plane':
        curl(q,'M36 64 C107 111 219 93 321 176 M220 124 L256 208 M138 96 L113 214',c['rust'],13)
        for x,y,s,a in [(103,208,1.10,-21),(246,119,1.20,22),(362,243,.61,37),(878,280,.76,15)]:
            plane(q.at(x,y,s,angle=a),c,small)
    elif k=='lotus':
        pad(q.at(722,588,2.1),c,small)
        lotus_group(q.at(215,552,1.86),c,small)

def landscape(p,c,b,rng,small,variant):
    # 1000 × 780 layout. Preserve room in front of the horizon for the main object.
    k=b.hero;extras=list(b.motifs[1:])
    tables=[o for o in extras if o in TABLE]
    plants=[o for o in extras if o in NATURE]
    places=[o for o in extras if o in LAND]
    other=[o for o in extras if o in LIVING]
    almost_night=b.dark
    used={k,'moon','rain'}
    i,w,a,g,j=c['ink'],c['cream'],c['color'],c['amber'],c['jade']
    if variant%2:p=p.at(1000,0,-1,1)
    if not b.has('house','lane'):
        sky(p,c,b,rng,small,(680 if not variant%3 else 642,225),159 if b.dark else 140)
    if b.water:
        river(p,c,rng,small)
    elif k not in ('house','lane'):
        gnd=p.at(0,0,layer='02 · 台面与阴影')
        path(gnd,'M33 569 C264 503 701 514 968 569 L902 673 774 713 132 711 Z',mix(g,c['paper'],.31))
        path(gnd,'M81 672 C251 682 598 625 926 654 L771 721 191 715 Z',mix(c['color'],c['paper'],.5))
        gnd.oval(508,689,346,mix(i,a,.35),ry=29)
        for xx,yy,ll in [(64,654,141),(198,727,110),(667,729,140),(818,673,92),(654,744,89)]:
            gnd.line([(xx,yy),(xx+ll,yy)],a,4)
    # Landmarks can become the backdrop for a specific figure, or be the subject.
    where=places[0] if places else None
    if where:
        used.add(where)
        if where in ('house','lane'):
            v=p.in_box(4,79,829,508,1100,680)
            (mansion if where=='house' else street)(v,c,rng,True)
        elif where=='bridge':
            place(p.at(509,358,4.12,layer='03 · 远桥'),where,c,small)
        elif where in ('tower','street'):
            place(p.at(243,326,1.90,layer='03 · 城市剪影'),where,c,small)
    if plants:
        _branches(p,c,b,plants[0],small);used.add(plants[0])
    if b.has('lantern') and k!='lantern':
        q=p.at(0,0,layer='03 · 年节灯火')
        for x,y,s in [(866,225,1.12),(122,255,.84)]:
            q.line([(x,74),(x,y)],c['rust'],5)
            lantern(q.at(x,y,s),c,small)
        used.add('lantern')
    if b.has('sail') and k!='sail':
        place(p.at(807,430,.95,layer='03 · 江帆'),'sail',c,small)
        used.add('sail')
    q=p.at(0,0,layer='04 · '+LABEL[k]+'主图')
    if k in PETS:
        if where in ('house','lane','street','tower'):
            x=670;y=502;s=2.
        elif where=='bridge':
            x=560;y=493;s=2.05
        else:x=500;y=417;s=2.92
        if k=='rabbit':s*=.902
        if other:x-=143;s*=.87
        if plants and plants[0]=='lotus':x+=54
        if tables:
            _food_pair(q.at(x,y-14,s*.925),c,b,tables[0],small)
            used.add(tables[0])
        else:pet(q.at(x,y,s),c,b,small)
        if other:
            vignette(q,other[0],c,b,740,526,1.7,5,small)
            used.add(other[0])
        if k=='panda' and not tables and 'bamboo' in b.motifs:
            curl(q.at(x,y,s),'M-42 72 C-38 47 -17 29 -4 11',c['jade'],4)
            for u,v,ang in [(-32,49,-73),(-31,43,22),(-14,23,74)]:
                leaf(q.at(x,y,s),u,v,35,ang,c['sage'])
    elif k=='porpoise':
        if where in ('bridge','tower','lane','house','street'):
            y=460;s=2.90
        else:y=365;s=3.45
        porpoise(q.at(499,y,s,angle=-6+variant%3*5),c,small)
        for dx,dy,r in [(291,227,12),(269,209,7),(816,381,8),(867,404,14),(238,371,10)]:
            q.oval(dx,dy,r,None,w,4)
        if '双' in b.text or '两只' in b.text or '亲子' in b.text:
            porpoise(q.at(774,519,1.17,angle=3),c,True)
        foam(p,c,small)
    elif k=='koi':
        # Fish curve around a shared pool. The second is not a duplicate silhouette.
        for x,y,r in [(287,488,91),(739,316,108),(533,560,104)]:
            q.oval(x,y,r,None,c['cream'],3,ry=r*.34)
            q.oval(x,y,r*.72,None,c['cream'],2.5,ry=r*.24)
        koi(q.at(449,341,2.54,angle=-4),c,small)
        if '一条' not in b.text:
            koi(q.at(730,493,1.84,angle=170),c,small,True)
        for x,y,r in [(486,606,8),(663,246,14),(799,282,11),(788,306,6)]:
            q.oval(x,y,r,None,w,3.4)
    elif k=='crane':
        crane(q.at(477 if not where else 547,381,3.16 if not where else 2.61,angle=-7),c,small)
        if '群' in b.text or '双' in b.text or '两只' in b.text:
            crane(q.at(759,540,1.15,angle=8),c,True)
        for x,y,a0 in [(137,678,-21),(158,688,15),(794,716,24),(820,696,56)]:
            leaf(q,x,y,143,a0,c['leaf'])
    elif k in ('house','lane'):
        (mansion if k=='house' else street)(q.in_box(12,89,986,610,1100,680),c,rng,small)
    elif k=='street':
        for xj in (157,857):place(q.at(xj,436,1.84),'street',c,True)
        place(q.at(500,388,3.24),'street',c,small)
    elif k=='tower':
        place(q.at(498,346,3.19),'tower',c,small)
    elif k=='bridge':
        place(q.at(505,382,4.32),'bridge',c,small)
        if 'sail' not in b.motifs:place(q.at(719,569,1.02),'sail',c,True)
    elif k=='boat':
        dragonboat(q.at(481,414,3.96),c,small)
        for j0 in range(4):tide(q,491,581+j0*25,375-35*j0,c['cream'],4)
    elif k in NATURE:
        if k=='lotus':lotus_group(q.at(460,436,3.88),c,small)
        elif k in ('cherry','plum','osmanthus'):
            twig(q.at(493,405,3.86,angle=-4),c,k,small)
            for dx,dy,a0 in [(851,203,7),(748,515,43),(545,648,124),(195,515,21),(812,576,160)]:
                fallen(q,dx,dy,53,a0,c['pink'] if k=='cherry' else c['red'] if k=='plum' else g)
        elif k=='plane':plane(q.at(506,386,3.09,angle=-13),c,small)
        else:bamboo(q.at(496,384,3.),c,small)
    elif k in ('coffee','tea'):
        drink(q.at(501,444,3.24),c,small,tea=k=='tea')
        if k=='coffee':
            for x0,y0,a0 in [(303,649,37),(225,634,-17),(732,647,18)]:
                bean(q.at(x0,y0,1.83,angle=a0),c)
            if b.has('plane'):plane(q.at(808,507,1.07,angle=21),c,small)
    elif k=='noodle':
        noodle(q.at(487,431,3.58),c,small)
    elif k=='lantern':
        for x0,y0,s in [(179,392,1.65),(821,392,1.65),(500,376,3.05)]:
            q.line([(x0,93),(x0,y0)],c['rust'],4.5)
            lantern(q.at(x0,y0,s),c,small)
    elif k=='moon':
        q.oval(470,370,234,w)
        path(q,'M143 414 C203 419 241 326 320 387 492 392 521 502 713 445 L603 509 380 538 266 497 Z',c['sky'])
        for j0 in range(4):tide(q,495,535+34*j0,276-25*j0,w,5)
    else:symbol(q.at(493,405,3.25),k,c,b,small)
    # Spare elements occupy their own slots rather than being discarded with the title.
    spare=[e for e in extras if e not in used]
    for t,(element,(x,y,s)) in enumerate(zip(spare,[(793,586,1.42),(184,608,1.29),(206,244,1.22),(773,265,1.11)])):
        vignette(p,element,c,b,x,y,s,angle=(-1)**t*7,small=small,layer='05 · '+LABEL[element])
    if b.has('lotus') and k=='koi':
        lotus(p.at(199,563,1.44,layer='05 · 近处荷花'),c,small)
    if k in PETS or k in TABLE or k in NATURE:
        q=p.at(0,0,layer='05 · 版画亮点')
        for x,y,r in [(118,385,28),(849,365,27),(873,443,16),(172,435,17),(781,91,19)]:
            facet(q,x,y,r,c['amber'] if b.dark else w)
