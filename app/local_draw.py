"""Small, stroke-safe drawing helpers shared by the three local print plates."""
from __future__ import annotations
import math
from functools import lru_cache
import re
from vector import mix,extents

@lru_cache(900)
def _ops(spec):
    toks=re.findall(r'[MLCZ]|-?(?:\d+(?:\.\d*)?|\.\d+)',spec)
    commands=[];op='M';j=0
    while j<len(toks):
        if toks[j] in ('M','L','C','Z'):
            op=toks[j];j+=1
        size={'M':2,'L':2,'C':6,'Z':0}[op]
        vals=tuple(map(float,toks[j:j+size]))
        if len(vals)!=size:raise ValueError('绘图路径不完整')
        commands.append((op,*vals))
        j+=size
        if op in ('M','Z'):op='L'
    return tuple(commands)

def path(p,s,f=None,l=None,w=2):
    p.draw(_ops(s),f,l,w)

def curl(p,s,color,w=2):
    path(p,s,None,color,w)

def leaf(p,x,y,r,angle,f,vein=None):
    q=p.at(x,y,r/100,angle=angle)
    path(q,'M0 0 C-35 -34 -20 -77 0 -100 C24 -65 28 -32 0 0 Z',f)
    if vein:curl(q,'M0 -7 C-3 -25 0 -51 0 -77',vein,3.4)

def arc(p,cx,cy,r,a,b,col,lw):
    a,b=map(math.radians,(a,b))
    n=max(1,math.ceil(abs(b-a)/(math.pi/2)))
    step=(b-a)/n
    ops=[('M',cx+r*math.cos(a),cy+r*math.sin(a))]
    k=4/3*math.tan(step/4)
    for _ in range(n):
        ca,sa=math.cos(a),math.sin(a)
        a+=step
        cb,sb=math.cos(a),math.sin(a)
        ops.append(('C',cx+r*(ca-k*sa),cy+r*(sa+k*ca),
                    cx+r*(cb+k*sb),cy+r*(sb-k*cb),cx+r*cb,cy+r*sb))
    p.draw(ops,None,col,lw)

def facet(p,x,y,r,col):
    p.at(x,y,r/10).poly([(0,-10),(2,-2),(8,0),(2,2),(0,10),(-2,2),(-8,0),(-2,-2)],col)

def tide(p,x,y,r,color,lw=2):
    q=p.at(x,y,r/100)
    curl(q,'M-100 0 C-78 -13 -70 -13 -50 0 -29 13 -21 13 0 0 21 -13 29 -13 50 0 70 13 78 13 100 0',color,lw*100/r)

def fit(p,first,x,y,w,h,gutter=.09):
    """Preserve aspect, applying a final conservative Bézier-control-point fit.

    Compose in printer mm first, then centre tightly. The engine enforces a
    minimum printable stroke, so leave that much extra space at the edges.
    """
    shapes=p.sheet.items[first:]
    if not shapes:raise ValueError('题材缺少图形。')
    bounds=[extents(sh.ops) for sh in shapes]
    left=min(b[0] for b in bounds);right=max(b[2] for b in bounds)
    top=min(b[1] for b in bounds);bottom=max(b[3] for b in bounds)
    stroke=max(sh.width for sh in shapes)
    pad=gutter+p.sheet.min_stroke/2
    s=min((w-2*pad)/(right-left+stroke),(h-2*pad)/(bottom-top+stroke))
    tx=x+(w-(left+right)*s)/2
    ty=y+(h-(top+bottom)*s)/2
    for sh in shapes:
        sh.ops=[(op,*(round(a*s+(ty if j%2 else tx),4) for j,a in enumerate(vals))) for op,*vals in sh.ops]
        if sh.width:sh.width=round(max(p.sheet.min_stroke,s*sh.width),4)
