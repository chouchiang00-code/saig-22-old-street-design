"""Original animal illustrations: portrait, river leap, carp and crane."""
from __future__ import annotations
import math
from local_draw import path,curl,leaf
from vector import mix

def fur_inks(b,c):
    s=b.text;animal=b.hero
    if animal=='panda':return c['cream'],c['ink'],c['milk']
    if animal=='rabbit':
        return (('#B2B4B3' if '灰兔' in s else '#75452C' if '棕兔' in s else c['cream']),c['pink'],c['milk'])
    if '黑猫' in s or '黑狗' in s or '黑犬' in s or '黑白猫' in s or '奶牛猫' in s or 'black cat' in s:
        return '#3F5054','#23353A',c['paper']
    if '白猫' in s or '白狗' in s or '白犬' in s:return c['milk'],'#CEBCA6',c['cream']
    if '蓝猫' in s or '灰猫' in s or '银渐层' in s:return '#8EACB5','#486678',c['paper']
    if '狸花' in s or '虎斑' in s:return '#B28969','#614137',c['cream']
    if '布偶' in s or '暹罗' in s:return '#E8D6B9','#755044',c['milk']
    return ('#EC9849' if animal=='cat' else '#D9843E','#A64A25',c['cream'])

def paw(p,c,fur,small=False):
    i=c['ink']
    path(p,'M-20 0 C-20 -26 20 -26 20 0 L20 8 C20 23 6 24 2 20 -5 25 -20 20 -20 7 Z',fur,i,3.7)
    if not small:curl(p,'M-7 19 L-7 11 M6 20 L6 12',i,2.8)

def pet(p,c,b,small=False,bust=False,table=False,kind=None):
    """Place a cup or a lifted bundle of noodles after drawing a seated pet."""
    k=kind or b.hero
    i,w,red=c['ink'],c['cream'],c['color']
    fur,stripe,white=fur_inks(b,c)
    if k!=b.hero:
        fur,stripe,white={'cat':('#F0A455','#B55D32',w),'dog':('#D98743','#A74F29',w),
          'panda':(c['cream'],i,c['milk']),'rabbit':(c['cream'],c['pink'],c['milk'])}[k]
    is_cat=k=='cat'
    if not bust:
        if k in ('cat','dog'):
            # The curled tail wraps behind the torso.
            path(p,'M28 60 C72 83 77 42 71 15 61 -18 101 -19 100 12 102 73 80 103 26 91 Z',fur,i,4)
            path(p,'M70 14 C61 -17 99 -17 100 8 L100 15 C90 8 81 8 70 14 Z',white)
            if is_cat:
                path(p,'M74 28 L99 24 98 33 75 36 Z M71 51 L95 46 93 55 66 61 Z M49 70 L69 90 59 94 41 71 Z',stripe)
        path(p,'M-59 69 C-61 34 -50 22 -31 8 L31 8 C51 26 68 44 63 75 59 97 16 93 0 93 -22 93 -57 97 -59 69 Z',fur,i,4.3)
        p.oval(0,64,38,white,ry=28)
        if k=='panda':
            for sign in (-1,1):
                a=p.at(0,0,sign,1)
                a.oval(50,54,20,i,ry=31)
                a.oval(37,78,26,i,ry=20)
                a.oval(45,76,9,mix(i,c['paper'],.23),ry=8)
        else:
            p.oval(0,35,45,red,i,3.4,ry=11)
            path(p,'M-27 38 L0 68 28 38 Z',red,i,3)
            p.oval(0,53,8,c['amber'],i,2.8)
            if not small:p.line([(-5,54),(5,54)],i,1.7)
            for side in (-1,1):
                q=p.at(0,0,side,1)
                path(q,'M19 62 L23 82 49 86 48 62',fur,i,3.4)
                paw(q.at(35,81,.80),c,white,small)
    # Head silhouettes and ears are distinct animals even at the smallest size.
    q=p.at(0,(-6 if k!='rabbit' else 5)+(17 if bust else 0),1,angle=-3 if k=='panda' else 0)
    if k=='panda':
        for z in (-1,1):
            a=q.at(0,0,z,1)
            a.oval(54,-62,26,i)
            a.oval(52,-63,15,mix(i,c['pink'],.45))
        path(q,'M-75 -7 C-75 -56 -52 -83 -4 -83 45 -86 73 -63 77 -12 83 25 56 49 0 48 -51 47 -82 29 -75 -7 Z',fur,i,4.2)
    elif k=='rabbit':
        for z in (-1,1):
            a=q.at(0,0,z,1)
            path(a,'M6 -29 C1 -77 23 -130 46 -120 70 -109 40 -57 28 -35 Z',fur,i,4)
            path(a,'M14 -46 C18 -93 37 -119 43 -109 53 -100 29 -62 22 -46 Z',c['pink'])
        path(q,'M-63 5 C-60 -33 -39 -59 0 -59 40 -59 58 -32 64 0 69 29 42 40 0 40 -39 40 -66 28 -63 5 Z',fur,i,4.2)
    else:
        outline=('M-69 -18 C-76 -46 -72 -87 -64 -91 -56 -94 -34 -81 -22 -67 '
                 'C-12 -69 10 -69 23 -66 38 -82 55 -94 64 -91 72 -88 76 -46 68 -19 '
                 'L77 -8 70 -8 77 4 70 6 C65 31 38 45 0 45 -39 45 -65 31 -70 6 L-77 4 -70 -8 -77 -8 Z'
                 if is_cat else
                 'M-66 -19 C-72 -46 -56 -82 -46 -89 -41 -94 -29 -83 -16 -65 '
                 'C-3 -68 9 -68 20 -64 31 -80 43 -91 48 -89 57 -85 75 -43 69 -15 '
                 'C83 20 53 46 0 46 -49 46 -81 21 -66 -19 Z')
        path(q,outline,fur,i,4.1)
        for side in (-1,1):
            a=q.at(0,0,side,1)
            path(a,'M35 -61 C39 -67 53 -77 59 -79 L62 -43 Z' if is_cat else
                   'M32 -60 L46 -77 C52 -71 58 -54 57 -43 Z',c['pink'],mix(i,stripe,.48),2.7)
        if is_cat:
            if '三花' in b.text:
                path(q,'M-65 -38 C-39 -68 -12 -54 -26 -30 -33 -12 -58 -9 -66 -23 Z',i)
                path(q,'M13 -62 C42 -72 69 -41 51 -19 35 -1 9 -20 13 -62 Z',white)
            else:
                path(q,'M-9 -65 C-4 -43 -3 -32 0 -31 5 -32 5 -50 9 -65 Z '
                       'M-28 -63 C-27 -57 -20 -46 -12 -42 L-16 -65 Z M28 -63 C27 -57 20 -46 12 -42 L16 -65 Z',stripe)
            for side in (-1,1):
                a=q.at(0,0,side,1)
                path(a,'M66 -21 L46 -17 66 -11 Z M66 -4 L47 -1 65 8 Z',stripe)
        else:
            for side in (-1,1):
                a=q.at(0,0,side,1)
                a.oval(28,-35,9,white,ry=5)
        path(q,'M-60 12 C-39 17 -20 11 -14 -6 -10 -18 10 -18 15 -5 23 11 37 13 60 12 '
               'C54 29 28 42 0 42 -27 42 -52 30 -60 12 Z',white)
    for side in (-1,1):
        a=q.at(0,0,side,1)
        ex=26 if k=='rabbit' else 30
        ey=-5 if k=='rabbit' else -13
        if k=='panda':
            a.at(32,-12,1,angle=-28).oval(0,0,19,i,ry=25)
            a.oval(ex,ey,9,w,ry=10)
        if '笑' in b.text or '眯' in b.text or (table and side>0 and is_cat):
            curl(a.at(ex,ey),'M-9 3 C-6 -7 6 -7 10 3',w if k=='panda' else i,4)
        else:
            if is_cat:
                a.oval(ex,ey,10,c['amber'] if '蓝眼' not in b.text else c['sky'],i,3,ry=12)
            a.oval(ex,ey,6.4 if is_cat or k=='panda' else 6.7,i,ry=9 if k!='panda' else 7)
            a.oval(ex-2*side,ey-4,2.6,c['milk'])
        a.oval(ex+10,11 if k=='rabbit' else 5,9,c['pink'],ry=4.6)
        if is_cat:
            curl(a,'M51 7 L85 1 M53 12 L84 16 M50 17 L74 28',i,2.6)
    if k=='dog':
        path(q,'M-10 12 L10 12 9 22 C8 33 -9 33 -10 21 Z',c['pink'],i,3)
        q.line([(0,14),(0,22)],c['red'],1.8)
    n=q.at(0,6 if k=='rabbit' else 0)
    path(n,'M-8 0 C-8 -4 8 -4 8 0 6 4 2 7 0 7 -2 7 -7 3 -8 0 Z',i)
    curl(n,'M0 6 C-2 14 -10 17 -15 11 M0 6 C2 14 10 17 15 11',i,2.9)
    if bust and not table:
        for side in (-1,1):paw(p.at(39*side,56,.90),c,i if k=='panda' else white,small)
    if k=='rabbit':
        knot=q.at(36,-46,1,angle=18)
        for x in [-1,1]:
            path(knot.at(0,0,x*.6,.6),'M0 0 C-13 -26 -37 -25 -29 -4 -24 7 -9 8 0 0 Z',red,i,2.7)
        knot.oval(0,0,6,c['amber'],i,1.6)

def porpoise(p,c,small=False):
    """Rounded forehead, short snout and continuous back of a finless porpoise."""
    i,f,w=c['ink'],mix('#557E92',c['sea'],.15),c['cream']
    # Flukes are in perspective behind a curling peduncle.
    path(p,'M-58 28 C-74 19 -86 16 -100 24 -81 24 -89 51 -59 47 C-83 63 -79 82 -65 89 -69 65 -33 52 -55 34 Z',f,i,3.4)
    path(p,'M-52 17 C-52 39 -30 52 -22 65 -17 66 -25 27 -43 20 Z',c['deep'],i,2.6)
    path(p,'M-57 48 C-72 31 -74 -33 -31 -58 -2 -76 44 -75 66 -56 75 -49 77 -44 80 -38 '
           'C101 -37 106 -24 94 -13 82 0 61 3 45 2 10 2 -5 -17 -32 -6 '
           'C-49 1 -58 21 -48 41 Z',f,i,3.7)
    path(p,'M-60 18 C-67 -30 -31 -66 14 -64 -14 -56 -45 -40 -60 18 Z',mix(c['sky'],w,.33))
    path(p,'M93 -24 C85 -18 70 -14 53 -17 26 -26 1 -34 -26 -20 -46 -9 -54 5 -54 21 '
           'C-50 -7 -26 -16 -4 -10 24 -3 61 11 90 -13 Z',w)
    path(p,'M18 -24 C3 -25 -4 7 -23 19 3 21 27 -7 24 -20 Z',c['deep'],i,2.7)
    path(p,'M14 -18 C10 -9 5 0 -9 12 10 5 15 -9 18 -15 Z',c['sky'])
    p.oval(53,-33,6.6,i)
    p.oval(55,-35,2.2,c['milk'])
    curl(p,'M67 -20 C75 -12 91 -23 96 -26',i,2.7)
    p.oval(53,-22,7,c['pink'],ry=3.4)
    if not small:
        curl(p,'M25 -57 C36 -56 42 -54 49 -51 M-54 39 C-69 33 -78 31 -84 28',c['cream'],2.2)
        for x,y,r in [(6,-43,2),(-2,-38,2.4),(-12,-39,1.5),(-19,-34,2)]:p.oval(x,y,r,c['cream'])

def koi(p,c,small=False,flip=False):
    i,w,g=c['ink'],c['cream'],c['amber']
    red=mix(c['red'],c['color'],.36) if not flip else mix(c['deep'],i,.35)
    orange=c['coral'] if not flip else c['sea']
    path(p,'M-50 17 C-96 3 -81 -33 -99 -49 -68 -39 -31 -13 -28 20 '
           'C-22 0 7 14 10 38 -3 39 -10 50 -30 47 Z',orange,i,3)
    path(p,'M-34 14 C-74 -26 -97 -41 -100 -74 -66 -64 -41 -44 -38 -19 '
           'C-27 -48 -12 -70 4 -72 10 -32 -9 4 -21 23 Z',w,i,3.2)
    path(p,'M-46 -19 C-58 -25 -81 -59 -93 -64 -72 -61 -58 -49 -46 -19 Z '
           'M-28 -4 C-26 -32 -9 -59 -3 -63 -4 -40 -14 -15 -28 -4 Z',red)
    path(p,'M25 -10 C4 -28 5 -48 21 -63 28 -51 47 -42 49 -22 Z',orange,i,3)
    path(p,'M-47 -10 C-39 39 -8 75 40 52 71 38 88 0 84 -34 '
           'C81 -69 59 -86 42 -83 23 -79 13 -54 16 -30 23 9 -3 33 -33 -14 Z',w,i,3.7)
    path(p,'M24 -64 C29 -79 44 -86 56 -79 65 -74 68 -66 72 -58 65 -54 62 -43 55 -45 45 -50 43 -64 24 -64 Z',red)
    path(p,'M19 -23 C25 -32 32 -31 40 -26 53 -18 51 -5 47 4 33 2 31 13 12 7 Z',orange)
    path(p,'M-12 20 C5 20 19 28 27 39 L22 52 C4 57 -6 51 -21 36 Z',red)
    path(p,'M65 -34 C74 -28 80 -25 80 -12 72 8 63 24 49 28 44 13 57 2 65 -12 Z',red)
    path(p,'M-41 6 L-35 23 -25 30 -21 16 Z',red)
    if not small:
        for x,y,a in [(26,15,14),(34,1,22),(36,24,31),(47,8,36),(48,-8,27),(58,-13,20),
                      (44,25,36),(18,28,46),(7,35,53),(31,35,49),(56,0,41),(-4,37,52)]:
            curl(p.at(x,y,1,angle=a),'M-5 -2 C-5 5 4 6 6 -2',c['ochre'],1.5)
        for k in (-1,1):
            curl(p.at(k*2,0),'M-39 -11 C-48 -34 -63 -49 -80 -57 M-29 3 C-12 -30 -12 -49 -6 -58',c['ochre'],1.6)
    path(p,'M64 13 C78 7 95 11 98 18 78 16 83 45 53 44 Z',g,i,3)
    path(p,'M16 -6 C-6 -12 -17 5 -13 16 -4 8 15 20 24 -3 Z',g,i,2.6)
    curl(p,'M29 -38 C45 -29 58 -29 72 -40',i,2.1)
    for x in (30,69):
        p.oval(x,-56,5.4,i)
        p.oval(x+1,-58,1.9,w)
    curl(p,'M45 -76 C53 -69 53 -85 61 -84 M41 -80 C39 -95 21 -89 20 -79',i,2.3)

def crane(p,c,small=False):
    i,w,a=c['ink'],c['cream'],c['red']
    # Spread wings with individually cut dark primaries and a curved trailing edge.
    p.line([(-45,22),(-88,26),(-110,31)],i,2.6)
    p.line([(-43,26),(-85,36),(-110,39)],i,2.3)
    path(p,'M14 5 C20 -26 37 -61 21 -100 36 -96 46 -80 43 -64 L52 -81 '
           'C63 -61 46 -30 46 -11 L39 10 Z',w,i,3)
    path(p,'M26 -93 C37 -86 43 -75 44 -61 L50 -73 52 -47 35 -52 Z',i)
    path(p,'M-78 15 C-36 22 -28 -1 18 4 27 5 31 -2 38 -3 '
           'C58 -5 57 -30 63 -35 70 -42 90 -38 90 -28 '
           'C83 -19 75 -23 70 -16 56 10 47 32 16 35 -15 39 -47 42 -78 15 Z',w,i,3.2)
    path(p,'M40 -3 C62 -9 50 -33 67 -35 L87 -28 '
           'C75 -23 71 -24 64 -10 52 16 49 26 26 31 L32 12 Z',i)
    path(p,'M86 -32 L119 -25 86 -24 Z',c['amber'],i,1.6)
    p.oval(75,-35,10,a,ry=5)
    p.oval(78,-29,3,w)
    path(p,'M-18 16 C-38 3 -40 -21 -56 -29 -82 -42 -91 -67 -89 -84 '
           'L-67 -67 -74 -92 -53 -72 -57 -99 -33 -70 -34 -95 -9 -61 '
           'C-3 -36 16 -11 29 9 20 23 0 25 -18 16 Z',w,i,3.1)
    path(p,'M-89 -82 L-66 -65 -74 -91 -52 -69 -57 -97 -34 -68 -34 -93 -11 -61 '
           'L-7 -41 -24 -54 -19 -38 -41 -53 -39 -44 -57 -53 -54 -43 -79 -59 Z',i)
    if not small:
        for k in range(4):
            curl(p.at(k*13,0),'M-56 -40 C-40 -37 -45 -9 -17 8',c['sage'],1.7)
        curl(p,'M-52 25 C-39 24 -26 32 -20 34',c['ochre'],1.8)
    # Far wing facing down.
    path(p,'M-2 33 C-15 42 -26 64 -33 83 L-16 72 -15 88 2 72 0 92 16 68 C25 56 31 35 32 30 Z',w,i,2.8)
    path(p,'M-29 79 L-15 70 -14 85 4 67 3 84 17 61 20 52 2 61 1 56 -16 63 Z',i)
