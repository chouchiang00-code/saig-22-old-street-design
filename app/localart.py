"""Offline illustrated print engine. Public API: describe(cfg), compose(...)."""
from __future__ import annotations
from itertools import combinations
import random
from params import seed
from local_brief import describe,parse,colors,WORDS
from vector import text_shape
from local_draw import fit,facet,tide
from local_panels import blocks,fan
from local_scenes import landscape

def _inscription(p,text,box,ink,side):
    """Keep short names like 丹顶鹤, 热干面 and 黎黄陂路 on a single line.

    For longer narrow cartouches evaluate the actual outline widths, preferring
    line breaks between phrases. Pen.typeset remains responsible for every glyph.
    """
    x,y,w,h=box
    if not side or len(text)>15 or not all('\u3400'<=ch<='\u9fff' for ch in text):
        return p.typeset(text,x,y,w,h,ink,850,5)
    if len(text)<4:return p.typeset(text,x,y,w,h,ink,850,1)
    locked=set()
    groups=['汉口','武汉','江岸','江滩','两岸','长江','东湖','傍晚','夜色','晚霞','烟雨','中秋节','老街','小橘猫','柴犬','大桥']
    for group in WORDS.values():groups.extend(term for term in group if len(term)>1 and not term.isascii())
    for term in groups:
        at=text.find(term)
        if at!=-1:locked.update(range(at+1,at+len(term)))
    best=None
    advances=[0]
    for ch in text:advances.append(advances[-1]+text_shape(ch,850,.055)[3]+.075)
    for num in range(1,4 if len(text)>=6 else 3):
        for cuts in combinations(range(1,len(text)),num-1):
            bounds=(0,*cuts,len(text))
            pieces=[text[a:b] for a,b in zip(bounds,bounds[1:])]
            line_widths=[advances[b]-advances[a] for a,b in zip(bounds,bounds[1:])]
            estimated=min(w/max(line_widths),h/(1.2*num-.14))
            penalty=.34*sum(1 for point in cuts if point in locked)
            penalty+=.11*sum(1 for seg in pieces if len(seg)==1)
            penalty+=.06*sum(1 for seg in pieces if seg[-1] in '和与的在')
            penalty+=.04*(num-1)
            score=estimated*(1-penalty)
            if best is None or score>best[0]:best=score,pieces
    lines=best[1]
    heights=[text_shape(seg,850,.055)[4] for seg in lines]
    maxw=max(text_shape(seg,850,.055)[3] for seg in lines)
    em=min(w/maxw,h/(max(heights)+(len(lines)-1)*1.20))
    if em<2.5:return p.typeset(text,x,y,w,h,ink,850,5)
    start=y+.5*h-((len(lines)-1)*.6)*em
    for j,seg in enumerate(lines):
        width=text_shape(seg,850,.055)[3]*em
        p.typeset(seg,x+(w-width)/2,start+j*em*1.2-em*.5,width,em,ink,850,1)
    p.sheet.title_lines=lines
    p.sheet.title_em=round(em*p.scale,3)

def compose(sheet,p,c,cfg,style,x,y,w,h,short):
    b=parse(cfg['theme'])
    if b is None:raise ValueError('未找到适合该主题的手绘母版。')
    c=colors(c,b,cfg)
    title=cfg.get('title') or cfg['theme']
    n=len(title);variant=cfg['variant']
    small=short<80
    rng=random.Random(seed(cfg))
    ink=c['cream'] if style=='C' else c['ink']
    high=c['amber'] if style=='C' else c['color']
    side=w/h>=1.44 and n<=15 and w>60
    # Set aside a physically independent inscription area before drawing.
    q=p.at(0,0,layer='06 · 定制题签')
    if side:
        tw=w*(.30 if n<=8 else .355);gap=w*.04
        aw=w-tw-gap;ah=h
        ax=x+tw+gap if style=='A' else x
        ay=y
        tx=x if style=='A' else x+w-tw
        q.label("HANKOU",tx,y+h*.056,tw,.066*h,high,780,.14)
        q.box(tx,y+.183*h,tw,short*.007,ink)
        q.box(tx,y+.792*h,tw,short*.007,ink)
        for off,r in ((-.19,.026),(0,.043),(.19,.026)):
            facet(q,tx+(.5+off)*tw,y+h*.893,h*r,high)
        title_box=(tx+.02*tw,y+.253*h,.96*tw,.464*h)
    else:
        band=.202 if n<=7 else .26 if n<=14 else .319 if n<=25 else .398 if n<=42 else .444
        if w/h<.63:band=max(.24,band-.033)
        aw=w;ah=h*(1-band-.038);ax=x;ay=y
        th=h*band
        margin=w*(.106 if n<=5 and w>=34 else .02)
        title_box=(x+margin,y+h-th,w-2*margin,th*.944)
        if margin>.05*w:
            for sign in (-1,1):facet(q,x+w*(.5+sign*.45),y+h-.52*th,min(w,h)*.043,high)
    first=len(sheet.items)
    painter=p.at(ax,ay,min(aw/1000,ah/800))
    if style=='A':landscape(painter,c,b,rng,small,variant)
    elif style=='B':blocks(painter,c,b,rng,small,variant,aw/ah)
    elif style=='C':fan(painter,c,b,rng,small,variant)
    else:raise ValueError('未知排版。')
    fit(p,first,ax,ay,aw,ah)
    _inscription(q,title,title_box,ink,side)
