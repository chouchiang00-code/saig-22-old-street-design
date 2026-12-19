"""Layout rules in mm. Separate print layers, safety marks, and proof-only dimensions."""
from __future__ import annotations
import math
import random
from architecture import mansion, street, star, plane_leaf, lantern
import designs
from params import THEMES, PRODUCTS, palette, motif, seed, job_id
from patterns import scenic, symbol, seal_building
from vector import Sheet, mix, text_shape, extents

def _footer(sheet,p,c,style,safe,short,k):
    # Each component of the explicit label has its own optical bounds.
    # Preserve all four glyphs after trimming and keep the hard 4 mm safety floor.
    border=safe+.36
    right=sheet.w-border; bottom=sheet.h-border
    # Count the full bleed rectangle as a second viewing size. Size the visible
    # ink outlines of AI, 生 and 成 independently, including in reversed color.
    text_h=max(2.7,min(sheet.W,sheet.H)*.056)
    spacing=text_h*.105
    chars=[]
    for pair in ('AI','生','成'):
        path,x,y,w,h=text_shape(pair,850,.02)
        chars.append((pair,text_h*w/h))
    span=sum(w for _,w in chars)+spacing*2
    start=right-span
    sheet.ai_rect=[start,bottom-text_h,span,text_h]
    ink=c['paper'] if style=='C' else c['ink']
    label=p.at(0,0,layer='08 · 裁切后可见的 AI 生成标识')
    x=start
    for pair,w in chars:
        label.label(pair,x,bottom-text_h,w,text_h,ink,850,.02,tag='AI生成 / ')
        x+=w+spacing
    # Controlled, optically balanced footer. The smaller editions use the shorter mark.
    mark=p.at(0,0,layer='09 · 街区署名与版号')
    mid=bottom-text_h*.5
    scale=text_h/100
    emblem=mark.at(border+short*.003,mid,scale)
    for i in (-1,0,1):
        dy=i*24
        emblem.draw([('M',1,dy+7),('C',39,dy-22,73,dy+22,110,dy-7)],None,ink,7)
    left=border+text_h*1.43
    # Keep an explicit clearance to the divider without squeezing the art
    # out of small labels with unusually deep bleed.
    rule_y=bottom-text_h-max(.6,short*.016)
    edge=short*.0014
    mark.line([(border+edge,rule_y),(right-edge,rule_y)],ink,short*.0026)
    phrase='WUHAN' if short<=78 else "JIANG'AN   /   WUHAN"
    mark.label(phrase,left,mid-text_h*.275,(start-left)*.79,text_h*.55,ink,730,.125,ax=0)
    return rule_y-max(.8,short*.022)

def _type(sheet,p,c,cfg,k,area,short,ink=None):
    x,y,w,h=area
    ink=ink or c['ink']
    title=cfg['title'] or cfg['theme']
    p.typeset(title,x,y,w,h,ink,weight=840,max_lines=5)

def _scene(sheet,p,c,cfg,k,rng,x,y,w,h,short):
    small=short<80
    target=cfg['title'] or cfg['theme']
    landscape=w/h>=1.29 and len(target)<=9 and short>=70
    roman=THEMES[k][3]
    upper=p.at(0,0,layer='06 · 街名题签')
    if landscape:
        # Upper-left sky is reserved for the lettering, not another illustration.
        art=p.in_box(x,y,w,h,1100,680)
        _type(sheet,upper,c,cfg,k,(x+.006*w,y+.02*h,.332*w,.170*h),short)
        upper.label(roman,x+.008*w,y+.215*h,.304*w,.044*h,c['color'],720,.11,ax=0)
        upper.box(x+.008*w,y+.296*h,w*.077,short*.007,c['color'])
        upper.oval(x+.103*w,y+.296*h+short*.0035,short*.007,c['color'])
    else:
        tall=h/w>1.02
        scene_height=min(h*(.68 if tall else .713),w*.652)
        art=p.in_box(x,y,w,scene_height,1100,680,align_y=.63)
        remaining=h-scene_height
        very_long=len(target)>16
        title_h=min(remaining*(.96 if very_long else .68),h*(.4 if very_long else .245))
        ty=y+scene_height+remaining*.035
        if tall:
            # Place a sky disc above the roof on the narrower formats.
            q=p.at(0,0,layer='01b · 远山色带')
            q.oval(x+w*.5,y+scene_height*.514,w*.28,mix(c['blue'],c['paper'],.62))
        _type(sheet,upper,c,cfg,k,(x+.018*w,ty,w*.964,title_h),short)
        if not very_long and remaining>.17*short:
            upper.label(roman,x+.044*w,ty+title_h+remaining*.082,w*.912,
                        min(short*.04,remaining*.162),c['color'],720,.144)
    if k=='bagong':
        mansion(art,c,rng,small)
    elif k=='lane':
        street(art,c,rng,small)
    else:
        scenic(art,k,c,rng,small,seed(cfg))

def _tile(sheet,p,c,cfg,k,rng,x,y,w,h,short):
    ink,light,gold,a=c['ink'],c['paper'],c['gold'],c['color']
    landscape=w/h>1.38 and len(cfg['title'] or cfg['theme'])<=11
    if landscape:
        area=(x,y,w*.682,h)
        name_area=(x+w*.72,y+.16*h,w*.263,.68*h)
    else:
        height=h*(.71 if len(cfg['title'] or cfg['theme'])<=14 else .56)
        area=(x,y,w,height)
        name_area=(x,y+height+(h-height)*.105,w,(h-height)*.81)
    xx,yy,ww,hh=area
    cells_x=3 if ww/hh>1.14 else 2
    cells_y=3 if hh/ww>1.12 else 2
    if ww/hh>1.83:cells_x=4
    if hh/ww>1.80:cells_y=4
    q=p.at(0,0,layer='02 · 重复格纹')
    q.box(xx,yy,ww,hh,ink)
    inset=short*.013
    q.box(xx+inset,yy+inset,ww-2*inset,hh-2*inset,light)
    dx,dy=(ww-4*inset)/cells_x,(hh-4*inset)/cells_y
    for row in range(cells_y):
        for col in range(cells_x):
            ox,oy=xx+inset*2+dx*col,yy+inset*2+dy*row
            opposite=(row+col+cfg['variant'])%2
            side=min(dx,dy)
            bg,fg=(c['light'],a) if not opposite else (a,light)
            v=q.at(ox+dx/2,oy+dy/2,layer=f'03 · 图格 {row+1}-{col+1}')
            v.box(-dx/2,-dy/2,dx,dy,bg)
            if opposite:
                # Preserve the window's silhouette against a contrast panel.
                v.oval(0,-side*.01,side*.42,gold if k=='bagong' else mix(a,ink,.15))
            for s in (-1,1):
                for t in (-1,1):
                    v.poly([(s*dx/2,t*dy/2),(s*(dx/2-side*.26),t*dy/2),
                            (s*dx/2,t*(dy/2-side*.26))],ink if not opposite else light)
                    if short>=72:
                        v.oval(s*(dx/2-side*.089),t*(dy/2-side*.089),side*.038,gold)
            symbol(v.at(0,0,side*.00784),k,c,bg,short<72,seed(cfg)+row*3+col,opposite)
    z=p.at(0,0,layer='06 · 题签与界线')
    xx,yy,ww,hh=name_area
    if landscape:
        z.box(xx,yy,ww,short*.006,a)
        z.box(xx,yy+hh,ww,short*.006,a)
        z.label('HANKOU',xx,yy+.077*hh,ww,hh*.072,ink,720,.14)
        _type(sheet,z,c,cfg,k,(xx+.02*ww,yy+.22*hh,.96*ww,.58*hh),short)
        for i in (-1,0,1):
            star(z,xx+ww*(.5+i*.22),yy+.9*hh,min(ww,hh)*.066,a)
    else:
        _type(sheet,z,c,cfg,k,(xx+.02*ww,yy,ww*.96,hh),short)

def _seal(sheet,p,c,cfg,k,rng,x,y,w,h,short):
    ink,light,a=c['ink'],c['paper'],c['color']
    # Reserve a dedicated title band once the inner inscription would become too
    # small. Decide per product from the actual outline, not just string length.
    _,_,_,letter_w,letter_h=text_shape(cfg['title'] or cfg['theme'],840,.055)
    em_inside=min(.462*min(w,h)/letter_w,.122*min(w,h)/letter_h)
    long=em_inside<3.45 or len(cfg['title'] or cfg['theme'])>9
    top_h=h*(.54 if long else 1)
    size=min(w,top_h)
    cx,cy=x+w*.5,y+top_h*.5
    line=mix(light,ink,.18)
    q=p.at(cx,cy,layer='02 · 销戳波纹')
    # Side bands only on the wider layouts. Otherwise they appear above and below.
    if w>size*1.12:
        for i in range(-3,4):
            yy=i*size*.078
            q.draw([('M',-.49*w,yy),('C',-.35*w,yy-size*.20,-.2*w,yy+size*.2,0,yy),
                    ('C',.2*w,yy-size*.20,.35*w,yy+size*.2,.49*w,yy)],None,line,size*.014)
    elif top_h>size*1.12:
        for i in (-1,1):
            yy=i*top_h*.463
            q.line([(-.4*w,yy),(-.12*w,yy)],line,size*.01)
            q.line([(.12*w,yy),(.4*w,yy)],line,size*.01)
            star(q,0,yy,size*.045,light)
    d=p.at(cx,cy,size/1000,layer='03 · 纪念章外圈')
    d.oval(0,0,476,light)
    for i in range(46):
        t=i*math.pi/23
        d.oval(465*math.cos(t),465*math.sin(t),28,light)
    d.oval(0,0,446,None,ink,15)
    d.oval(0,0,410,None,a,5)
    for i in range(13):
        t=math.radians(-144+i*9)
        d.oval(355*math.cos(t),355*math.sin(t),9,a)
    for i in (-1,1):
        star(d,i*328,-19,68,a)
        d.oval(i*261,-175,14,ink)
        d.oval(i*284,185,10,ink)
    d=d.at(0,0,layer='04 · 建筑局部与图记')
    if k=='bagong':
        seal_building(d.at(0,8,1.42),c)
    elif k=='lane':
        plane_leaf(d.at(-36,-90,4.2,angle=-13),a,ink)
        lantern(d,128,103,1.69,ink,light,a,False)
    else:
        symbol(d.at(0,-75,4.24),k,c,light,short<74,seed(cfg))
    d.line([(-203,154),(203,154)],ink,8)
    if long:
        d.label('HANKOU',-199,200,398,65,ink,750,.1)
        _type(sheet,p.at(0,0,layer='06 · 题签'),c,cfg,k,(x+.04*w,y+top_h+.025*h,.92*w,h-top_h-.045*h),short,light)
    else:
        _type(sheet,d.at(0,0,layer='06 · 题签'),c,cfg,k,(-231,175,462,122),short)
    star(d,0,344,31,a)

def artwork(cfg,style,product):
    if style not in ('A','B','C') or product not in PRODUCTS:
        raise ValueError('请选择方案 A、B、C 及其中一件产品。')
    prod=cfg['products'][product]
    w,h,b,s=(prod[name] for name in ('w','h','bleed','safe'))
    key=f'{job_id(cfg)}-{style}-{product}'
    sheet=Sheet(w,h,b,s,key,cfg['title'] or cfg['theme'],.28 if product=='tote' else .20)
    p=sheet.pen
    c=palette(cfg)
    k=motif(cfg['theme'])
    rng=random.Random(seed(cfg))
    short=min(w,h)
    back=c['paper'] if style!='C' else c['ink']
    p.at(0,0,layer='01 · 通底出血').box(-b,-b,w+2*b,h+2*b,back)
    # Compute the bottom reservation before painting the main image.
    edge=_footer(sheet,p,c,style,s,short,k)
    footer=sheet.items[1:]
    sheet.items=sheet.items[:1]
    # Rectangles allocated to art stay inside the safe area, even at max travel.
    border=s+.55
    width,height=w-2*border,edge-border
    padx=max(.3,cfg['space']*.005*width)
    pady=max(.3,cfg['space']*.005*height)
    x=border+padx*(1+cfg['x']/100)
    y=border+pady*(1+cfg['y']/100)
    size=(width-2*padx,height-2*pady)
    if min(size)<20:
        raise ValueError('安全区内空间不足，请减小留白或调整尺寸。')
    source=designs.describe(cfg)['source']
    if source=='mix':designs.localart.compose(sheet,p,c,cfg,style,x,y,*size,short)
    elif source in ('ai','type'):designs.custom(sheet,p,c,cfg,style,x,y,*size,short)
    else:{'A':_scene,'B':_tile,'C':_seal}[style](sheet,p,c,cfg,k,rng,x,y,*size,short)
    if source=='ai':sheet.notes.append('模型原图经分色转曲，细节有简化。请检查小字、轮廓与细线，核对授权和历史外观。')
    sheet.items.extend(footer)
    if sheet.title_em<3.1: sheet.notes.append('题签偏小，打样前请放大核看。')
    return sheet
