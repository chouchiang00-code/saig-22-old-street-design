"""A small paired vector renderer. Every path is resolved once in physical millimetres.
The printer PDF and the editable SVG execute the exact same geometry and colors.
"""
from __future__ import annotations

import io
import math
import threading
from dataclasses import dataclass
from functools import lru_cache
from html import escape
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from pypdf import PdfReader, PdfWriter

ICC_BYTES=(Path(__file__).parent/'sRGB.icc').read_bytes()
FONT_PATH=Path(__file__).parent/'fonts'/'NotoSerifSC-VF.ttf'
FONT=TTFont(FONT_PATH, lazy=True)
CMAP=FONT.getBestCmap()
LOCK=threading.RLock()
UPM=FONT['head'].unitsPerEm

class PathPen(BasePen):
    """Normalize TrueType and composite outlines to closed cubic and line segments."""
    def __init__(self,glyphSet):
        super().__init__(glyphSet)
        self.ops=[]
    def _moveTo(self,p):
        self.ops.append(('M',*p))
    def _lineTo(self,p):
        self.ops.append(('L',*p))
    def _curveToOne(self,a,b,p):
        self.ops.append(('C',*a,*b,*p))
    def _closePath(self):
        self.ops.append(('Z',))
    def _endPath(self):
        self.ops.append(('Z',))

@lru_cache(8)
def font_for(weight):
    return FONT.getGlyphSet(location={'wght':weight})

@lru_cache(2560)
def glyph(char,weight):
    if ord(char) not in CMAP:
        raise ValueError(f'字体缺少「{char}」，请替换该字。')
    with LOCK:
        gs=font_for(weight)
        g=gs[CMAP[ord(char)]]
        pen=PathPen(gs)
        g.draw(pen)
        return g.width,tuple(pen.ops)

@lru_cache(250)
def text_shape(s,weight=700,tracking=.04):
    advance=0
    out=[]
    for ch in s:
        width,ops=glyph(ch,weight)
        for cmd,*xy in ops:
            out.append((cmd,*(round((pt+advance)/UPM if i%2==0 else -pt/UPM,6)
                                for i,pt in enumerate(xy))))
        advance+=width+tracking*UPM
    if not out:
        raise ValueError('文字不可为空，请输入题签。')
    xmin,ymin,xmax,ymax=extents(out)
    return out,xmin,ymin,xmax-xmin,ymax-ymin

def extents(ops):
    x=[p for op in ops for p in op[1::2]]
    y=[p for op in ops for p in op[2::2]]
    return min(x),min(y),max(x),max(y)

def fmt(x):
    return f'{x:.4f}'.rstrip('0').rstrip('.') or '0'

def rgb(color):
    return tuple(int(color[i:i+2],16)/255 for i in (1,3,5))

def mix(a,b,t):
    return '#'+''.join(f'{round(255*(x*(1-t)+y*t)):02X}' for x,y in zip(rgb(a),rgb(b)))

@dataclass(slots=True)
class Shape:
    layer: str
    ops: list
    fill: str|None
    stroke: str|None
    width: float
    name: str=''

class Pen:
    def __init__(self, sheet, layer='Canvas', matrix=(1,0,0,1,0,0)):
        self.sheet=sheet
        self.layer=layer
        self.matrix=matrix
        a,b,c,d,_,_=matrix
        self.scale=math.sqrt(abs(a*d-b*c))
    def at(self,x,y,s=1,sy=None,angle=0,layer=None):
        """Create a child drawing system; no implicit clipping or aspect changes."""
        t=math.radians(angle)
        co,si=math.cos(t),math.sin(t)
        sy=s if sy is None else sy
        a,b,c,d,e,f=self.matrix
        m=(s*(a*co+c*si),s*(b*co+d*si),
           sy*(-a*si+c*co),sy*(-b*si+d*co),
           a*x+c*y+e,b*x+d*y+f)
        return Pen(self.sheet,layer or self.layer,m)
    def in_box(self,x,y,w,h,iw,ih,align_x=.5,align_y=.5,layer=None):
        s=min(w/iw,h/ih)
        return self.at(x+(w-s*iw)*align_x,y+(h-s*ih)*align_y,s,layer=layer)
    def draw(self,ops,fill=None,stroke=None,width=1,name=''):
        a,b,c,d,e,f=self.matrix
        out=[]
        for cmd,*args in ops:
            points=[]
            for x,y in zip(args[::2],args[1::2]):
                points.extend((round(a*x+c*y+e,4),round(b*x+d*y+f,4)))
            out.append((cmd,*points))
        lw=round(max(self.sheet.min_stroke,width*self.scale),4) if stroke else 0
        self.sheet.items.append(Shape(self.layer,out,fill,stroke,lw,name))
    def poly(self,pts,color,stroke=None,width=1):
        self.draw([('M',*pts[0]),*(('L',*p) for p in pts[1:]),('Z',)],color,stroke,width)
    def line(self,pts,color,width=1):
        self.draw([('M',*pts[0]),*(('L',*p) for p in pts[1:])],None,color,width)
    def box(self,x,y,w,h,color,stroke=None,width=1):
        self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],color,stroke,width)
    def oval(self,x,y,r,color,stroke=None,width=1,ry=None):
        q=ry if ry is not None else r
        i,j=r*.55228475,q*.55228475
        self.draw([('M',x+r,y),('C',x+r,y+j,x+i,y+q,x,y+q),
                   ('C',x-i,y+q,x-r,y+j,x-r,y),
                   ('C',x-r,y-j,x-i,y-q,x,y-q),
                   ('C',x+i,y-q,x+r,y-j,x+r,y),('Z',)],color,stroke,width)
    def label(self,s,x,y,w,h,color,weight=700,tracking=.04,ax=.5,ay=.5,tag=''):
        path,xmin,ymin,gw,gh=text_shape(s,weight,tracking)
        u=min(w/gw,h/gh)
        ox=x+(w-gw*u)*ax
        oy=y+(h-gh*u)*ay
        self.at(ox-u*xmin,oy-u*ymin,u).draw(path,color,name=tag+s)
        return (ox,oy,gw*u,gh*u)
    def typeset(self,s,x,y,w,h,color,weight=800,max_lines=4,align=.5,tag='题签 / '):
        # Size by character advance, not by the ink bounds of each line.
        # Balance lines by approximate CJK/ASCII widths and avoid isolated punctuation.
        gap=.055
        advances=[glyph(ch,weight)[0]/UPM+gap for ch in s]
        choices=[]
        for n in range(1,min(max_lines,len(s))+1):
            lines=[]; start=0
            for i in range(n):
                left=n-i
                if left==1:
                    end=len(s)
                else:
                    target=sum(advances[start:])/left
                    end=min(range(start+1,len(s)-left+2),
                            key=lambda e: abs(sum(advances[start:e])-target)+
                                           (.8 if s[e:e+1] in '，、。）！？：；”' else 0))
                token=s[start:end].strip()
                if token:
                    lines.append(token)
                start=end
            if not lines: continue
            shapes=[text_shape(line,weight,gap) for line in lines]
            # A level baseline is preserved even for very short punctuation glyphs.
            top=min(a[2] for a in shapes); upper=max(a[2]+a[4] for a in shapes)
            line_step=max(1.24,upper-top+.16)
            length=upper-top+(len(lines)-1)*line_step
            u=min(w/max(a[3] for a in shapes),h/length,h*1.13)
            choices.append((u*(1-.045*(n-1)),u,lines,shapes,top,line_step,length))
        _,u,lines,shapes,top,step,length=max(choices,key=lambda f:f[0])
        for j,(line,(outline,xmin,_,gw,_)) in enumerate(zip(lines,shapes)):
            self.at(x+(w-u*gw)*align-u*xmin,y+.5*(h-u*length)+u*(j*step-top),u).draw(outline,color,name=tag+line)
        self.sheet.title_lines=lines
        self.sheet.title_em=round(u*self.scale,3)
        if self.sheet.title_em < 2.45:
            raise ValueError('题签在这件产品上会小于 2.45 mm 字身，请缩短文字、减小留白或放大产品。')
        return u

class Sheet:
    def __init__(self,width,height,bleed,margin,key,title,min_stroke=.2):
        self.w,self.h,self.b,self.margin=width,height,bleed,margin
        self.W,self.H=width+2*bleed,height+2*bleed
        self.key,self.title,self.min_stroke=key,title,min_stroke
        self.items=[]
        self.pen=Pen(self)
        self.title_lines=[]
        self.title_em=0
        self.notes=[]
    def svg(self,trim=False,proof=False):
        b=self.b
        x,y,w,h=(0,0,self.w,self.h) if trim else (-b,-b,self.W,self.H)
        result=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{fmt(w)}mm" height="{fmt(h)}mm" viewBox="{fmt(x)} {fmt(y)} {fmt(w)} {fmt(h)}">',
                f'<title>{escape(self.title)} / {self.key} / AI生成</title>',
                '<desc>原创程序矢量，题签已转曲。文创意象，非测绘复原。实测框见同名 PDF。</desc>']
        layer=None
        for item in self.items:
            if layer!=item.layer:
                if layer is not None: result.append('</g>')
                layer=item.layer
                result.append(f'<g inkscape:groupmode="layer" inkscape:label="{escape(layer)}" fill-rule="nonzero" stroke-linejoin="round" stroke-linecap="round">')
            attrs='fill="'+(item.fill or 'none')+'"'
            if item.stroke: attrs+=f' stroke="{item.stroke}" stroke-width="{fmt(item.width)}"'
            if item.name: attrs+=f' aria-label="{escape(item.name)}"'
            path=''.join(cmd+' '.join(fmt(v) for v in xy) for cmd,*xy in item.ops)
            result.append(f'<path {attrs} d="{path}"/>')
        if layer is not None: result.append('</g>')
        if proof:
            result.append('<g inkscape:groupmode="layer" inkscape:label="校样线 · 不印刷" fill="none" stroke-width=".28">')
            for offset,color in [(0,'#E83659'),(self.margin,'#007E94')]:
                result.append(f'<rect x="{offset}" y="{offset}" width="{self.w-2*offset}" height="{self.h-2*offset}" stroke="{color}" stroke-dasharray="1.45,0.85"/>')
            result.append('</g>')
        return '\n'.join(result+['</svg>']).encode()
    def pdf(self):
        target=io.BytesIO()
        width,height=self.W*mm,self.H*mm
        b=self.b*mm
        page=Canvas(target,pagesize=(width,height),pageCompression=1,invariant=1,
                    trimBox=(b,b,width-b,height-b),bleedBox=(0,0,width,height),
                    cropBox=(0,0,width,height))
        page.translate(b,height-b)
        page.scale(mm,-mm)
        page.setLineCap(1)
        page.setLineJoin(1)
        for item in self.items:
            path=page.beginPath()
            for op,*xy in item.ops:
                if op=='M': path.moveTo(*xy)
                elif op=='L': path.lineTo(*xy)
                elif op=='C': path.curveTo(*xy)
                elif op=='Z': path.close()
            if item.fill:
                page.setFillColorRGB(*rgb(item.fill))
            if item.stroke:
                page.setStrokeColorRGB(*rgb(item.stroke))
                page.setLineWidth(item.width)
            page.drawPath(path,fill=int(bool(item.fill)),stroke=int(bool(item.stroke)),fillMode=1)
        page.showPage()
        page.save()
        # Remove ReportLab's unused Helvetica preamble: all typography is paths.
        reader=PdfReader(target)
        out=PdfWriter()
        pg=reader.pages[0]
        from pypdf.generic import DecodedStreamObject, NameObject
        import re
        stream=DecodedStreamObject()
        raw=pg.get_contents().get_data()
        raw=re.sub(rb'BT\s+/F\d+\s+[\d.]+\s+Tf\s+[\d.]+\s+TL\s+ET',b'',raw)
        if b' Tf' in raw or b' Tj' in raw:
            raise RuntimeError('印稿中有未转曲文字。')
        stream.set_data(raw)
        pg[NameObject('/Contents')]=stream
        pg['/Resources'].pop('/Font',None)
        saved=out.add_page(pg)
        from pypdf.generic import ArrayObject,DictionaryObject,NumberObject
        profile=DecodedStreamObject()
        profile.set_data(ICC_BYTES)
        profile[NameObject('/N')]=NumberObject(3)
        profile[NameObject('/Alternate')]=NameObject('/DeviceRGB')
        # Bind every RGB operator to the supplied profile while preserving vector outlines.
        saved['/Resources'][NameObject('/ColorSpace')]=DictionaryObject({
            NameObject('/DefaultRGB'):ArrayObject([NameObject('/ICCBased'),out._add_object(profile)])})
        saved.compress_content_streams(level=6)
        out.add_metadata({'/Title':self.title+' · '+self.key,'/Author':'墨以江岸 · 老街印局',
                          '/Subject':'AI生成 | 原创程序矢量 | RGB 打样稿','/Creator':'Moyi Press / 22'})
        final=io.BytesIO()
        out.write(final)
        return final.getvalue()
