"""Resolve each subject to an illustrated scene, a text poster or an approved AI colour separation."""
from __future__ import annotations
from functools import lru_cache
from math import sin,cos,pi
from pathlib import Path
from architecture import star
from vector import mix,text_shape
from params import THEMES,motif,seed
from tracing import panels
try:import localart
except ModuleNotFoundError as exc:
    if exc.name!='localart':raise
    localart=None

def describe(cfg):
    theme=cfg['theme']
    if cfg.get('drawing'):
        d=cfg['drawing']
        n=len(d['crops'])
        return dict(key='atelier',source='ai',elements=[theme,{'print':'套色版画','blue':'青花瓷绘','sugar':'缤纷彩贴'}[d['receipt']['recipe']]],
                 names=['主题画报','双纹织锦' if n==4 else '连缀印花','珍藏圆章'],
                 descriptions=['主插画与题签分栏，保留完整主体和干净的印边。',
                     '两枚提炼图形错落铺排，衬以菱形与撞色格。' if n==4 else '同一图形作镜向拼排，与双色格交织。',
                     '深色底衬和邮票齿边，围合主题图记。'],
                 sources=[],recipe=d['receipt']['recipe'])
    local=localart.describe(cfg) if localart else None
    if local:return {**local,'source':'mix'}
    k=motif(theme)
    if k=='tile':
        return dict(key=k,source='type',names=['字里江岸','叠字拼花','题字邮戳'],elements=[theme],
                    descriptions=['从题目提取字形，以大字、留白和套色阴影构成文字海报。','题中字形与斜纹色块交错成连续印花。',
                    '把题中首字压成朱文印记，置入齿边邮戳。'],sources=[])
    t=THEMES[k]
    return dict(key=k,source='ink',names=list(t[:3]),descriptions=list(t[4:]),elements=[{'bagong':'巴公房子','lane':'黎黄陂路','river':'江上风物','flower':'花卉','tea':'杯盏','rain':'夜雨街灯','cloud':'云与飞鸟'}[k]],sources=[])
def required_panels(cfg,s):
    if not cfg.get('drawing'):return []
    full=len(cfg['drawing']['crops'])==4
    return {'A':[0],'B':[1,2],'C':[3]}[s] if full else [0]
def stamp(p,page,x,y,w,h,style,c,*,flip=False,toned=False,ground=None):
    paths,(ox,oy,sw,sh)=page
    scale=min(w/sw,h/sh)
    ink=p.at(x+(w+sw*scale*(1 if flip else -1))*.5,y+(h-sh*scale)*.5,-scale if flip else scale,scale)
    ink=ink.at(-ox,-oy)
    for color,ops in paths:
        if min(int(color[j:j+2],16) for j in (1,3,5))>=244:color=ground or c['paper']
        if toned:
            u=sum(int(color[i:i+2],16) for i in (1,3,5))/765
            color=mix(c['ink'],c['paper'],min(1,max(0,(u-.18)*1.45)))
        ink.draw(ops,color)
def line_type(p,c,cfg,x,y,w,h,color=None):
    p.at(0,0,layer='06 · 定制题签').typeset(cfg['title'] or cfg['theme'],x,y,w,h,color or c['ink'],850,5)
def monogram(p,c,cfg,x,y,w,h,j=0,swap=False,one=False):
    letters=[i for i in cfg['theme'] if i.isalnum()] or [cfg['theme'][0]]
    g=letters[j%len(letters)]
    if one:
        p.label(g,x+.07*w,y+.07*h,w*.86,h*.86,c['ink'] if swap else c['color'],900,.01)
        return
    accent,gold,ink=c['color'],c['gold'],c['ink']
    p.box(x,y,w,h,ink)
    q=min(w,h)
    p.oval(x+.72*w,y+.29*h,.242*q,gold)
    for i in range(6):
        l=.11+.142*i
        p.line([(x+l*w,y+.15*h),(x+(l+.095)*w,y+.84*h)],mix(ink,c['paper'],.12),q*.011)
    for dx,dy,color in [(0,0,accent),(-.023,-.022,c['paper'])]:
        p.label(g,x+(.075+dx)*w,y+(.072+dy)*h,.89*w,.87*h,color,930,.03)
    star(p,x+.11*w,y+.1*h,q*.049,gold)
def custom(sheet,p,c,cfg,style,x,y,w,h,short):
    d=cfg.get('drawing')
    pages=panels(d) if d else []
    full=len(pages)==4
    title=cfg['title'] or cfg['theme']
    count=len(title)
    big=count>14
    ink,a,light,gold=c['ink'],c['color'],c['paper'],c['gold']
    def picture(j,xx,yy,ww,hh,**kw):
        v=p.at(0,0,layer=f'04 · 定制主图 {j+1}' if d else '04 · 主题字形')
        if d:stamp(v,pages[j if full else 0],xx,yy,ww,hh,style,c,**kw)
        else:monogram(v,c,cfg,xx,yy,ww,hh,j,swap=kw.get('flip',False),one=style!='A')
    q=p.at(0,0,layer='02 · 版式与留白')
    if style=='A':
        side=w/h>1.27 and short>53 and count<=21
        if side:
            sz=min(h*.994,w*.604)
            xx=x+w-sz;yy=y+(h-sz)/2
            ww=w-sz-.054*w
            tx=x+.012*w
            q.label("HANKOU",tx,y+.04*h,ww,.069*h,ink,780,.18,ax=0)
            q.box(tx,y+.156*h,ww,.008*h,ink)
            q.oval(tx+.026*h,y+.865*h,.026*h,a)
            q.oval(tx+.099*h,y+.865*h,.026*h,gold)
            q.oval(tx+.172*h,y+.865*h,.026*h,c['green'])
            q.label("01",tx+ww*.715,y+.817*h,.257*ww,.087*h,a,850,.064,ax=1)
            line_type(p,c,cfg,tx,y+.227*h,ww,.5*h)
        else:
            sz=min(w*.982,h*(.61 if big else .716))
            xx=x+(w-sz)/2;yy=y
            gap=xx-x
            if gap>.14*w:
                for sign in (1,-1):
                    x0=x+w/2+sign*(sz*.5+gap*.48)
                    q.box(x0-.004*w,y+sz*.12,.008*w,sz*.76,a)
                    for t in [.052,.948]:star(q,x0,y+t*sz,min(gap*.25,sz*.049),gold)
            line_type(p,c,cfg,x+.024*w,y+sz+(h-sz)*.113,.952*w,(h-sz)*.822)
        q.box(xx,yy,sz,sz,ink)
        border=sz*.009
        q.box(xx+border,yy+border,sz-2*border,sz-2*border,light)
        pad=.019*sz
        picture(0,xx+pad,yy+pad,sz-2*pad,sz-2*pad,ground=light)
    elif style=='B':
        landscape=w/h>1.33 and count<13
        bw,bh=(w*.694,h) if landscape else (w,h*(.58 if big else .708))
        cols=3 if bw>bh*1.14 else 2
        rows=3 if bh>bw*1.28 else 2
        if not full and d:cols=rows=2
        q.box(x,y,bw,bh,ink)
        k=short*.0105
        dx=(bw-2*k)/cols;dy=(bh-2*k)/rows
        for i in range(rows):
            for j in range(cols):
                ox=x+k+j*dx;oy=y+k+i*dy
                r=(i+j+cfg['variant'])%2
                cell=p.at(0,0,layer=f'03 · 拆分纹样 {i+1}-{j+1}')
                bg=light if not r else mix(light,c['blue'],.37)
                cell.box(ox,oy,dx,dy,bg)
                z=min(dx,dy)
                if not r and not d:
                    cell.oval(ox+dx*.5,oy+dy*.5,z*.449,mix(c['gold'],light,.64))
                for t in [0,1]:
                    for u in [0,1]:
                        a1=ox+dx*t;a2=oy+dy*u
                        cell.poly([(a1,a2),(a1+(1-2*t)*z*.16,a2),(a1,a2+(1-2*u)*z*.16)],ink if r else a)
                picture((1+r if d else i*cols+j),ox+dx*.093,oy+dy*.087,dx*.814,dy*.826,
                    flip=(j%2==1 and (not d or not full or cfg['variant']%2)),toned=False,ground=bg)
        if landscape:
            line_type(p,c,cfg,x+w*.732,y+h*.156,w*.26,h*.673)
            for a0 in (.064,.935):q.box(x+w*.727,y+h*a0,w*.262,.005*h,a)
        else:line_type(p,c,cfg,x+w*.02,y+bh+(h-bh)*.102,w*.96,(h-bh)*.815)
    else:
        side=w/h>1.40 and count<=16
        size=min(h*.987 if side else h*(.574 if big else .728),w*(.61 if side else .988))
        cx=x+(size/2 if side else w/2);cy=y+(h/2 if side else size/2)
        if not side and w-size>size*.14:
            for j in [-1,1]:
                a0=cx+j*size*.522
                zz=cx+j*w*.485
                for row in range(5):
                    at=cy+(row-2)*size*.096
                    f=zz-a0
                    q.draw([('M',a0,at),('C',a0+f*.35,at-size*.067,a0+f*.65,at+size*.067,zz,at)],None,light,size*.008)
        q.oval(cx,cy,size*.473,light)
        for t in range(48):
            theta=t*pi/24
            q.oval(cx+.46*size*cos(theta),cy+.46*size*sin(theta),size*.032,light)
        q.oval(cx,cy,size*.445,a,ink,size*.012)
        q.oval(cx,cy,size*.423,light)
        # Bound a square by its circumscribed circle if the fourth motif is not itself an emblem.
        width=size*(.78 if full and d else .584)
        if full and d:
            # Keep all artwork inside the signed safe area, including non-circular motifs.
            width=size*(.785 if _looks_round(pages[3]) else .602)
        picture(3,cx-width*.5,cy-width*.5,width,width)
        if side:
            sx=x+size+.044*w;sw=x+w-sx-.018*w
            line_type(p,c,cfg,sx,y+.189*h,sw,.606*h,light)
            for v in (.096,.895):q.box(sx,y+v*h,sw,short*.005,gold)
        else:
            line_type(p,c,cfg,x+w*.025,y+size+(h-size)*.088,.95*w,(h-size)*.84,light)
def _looks_round(page):
    paths,(x,y,w,h)=page
    for color,ops in paths:
        if min(int(color[j:j+2],16) for j in (1,3,5))>=238:continue
        if len(ops)<14 and len(ops)>4 and any(op[0]=='L' for op in ops) and any(len(op)>1 and op[-1]==0 for op in ops):continue
        for op in ops:
            if len(op)>1 and ((op[-2]-x)/w-.5)**2+((op[-1]-y)/h-.5)**2>.282:
                return False
    return True
