"""A non-production proof sheet at true physical scale. Each job has exterior crop marks and a 100 mm gauge."""
from __future__ import annotations
import io
from pypdf import PdfReader,PdfWriter
from vector import Sheet,Shape
from params import PRODUCTS,palette
from materials import stock

K='#183B38';S='#B44630';GRAY='#605F59'
def paper(W,H):
    for n,w,h in [('A4',210,297),('A3',297,420),('A2',420,594),('A1',594,841)]:
        for a,b in ((w,h),(h,w)):
            if W<=a-38 and H<=b-104:return n,a,b
    raise ValueError('当前尺寸超过校样纸张范围，请单独导出矢量印刷稿。')
def placement(sheet):
    n,w,h=paper(sheet.W,sheet.H)
    return dict(paper=n,mm=[w,h],bleed_origin_mm=[round((w-sheet.W)/2,3),round((h-sheet.H)/2-2,3)],gauge_mm=100,scale='1:1')
def proofpage(sheet,cfg,style,prod):
    where=placement(sheet)
    W,H=where['mm'];xx,yy=where['bleed_origin_mm']
    page=Sheet(W,H,0,0,sheet.key+'-1to1',sheet.title+' · 实长校样',.12)
    p=page.pen
    p.box(0,0,W,H,'#FFFFFF')
    label=PRODUCTS[prod]
    p.label('墨以江岸   /   等比打样',14,12,W*.55,5.4,K,860,.07,ax=0)
    p.label(f"{where['paper']}   /   100%     1:1",W-83,12,69,4.9,S,800,.06,ax=1)
    p.box(14,21,W-28,.48,K)
    p.label(f'方案 {style}    {label}     {sheet.w:g} × {sheet.h:g} mm',14,25,W-95,4.3,K,820,.04,ax=0)
    p.label('AI生成   /   校样专用',W-79,25,65,3.5,K,760,ax=1)
    p.label(f'四边各 {sheet.b:g} mm 出血    含出血 {sheet.W:g} × {sheet.H:g} mm    安全边 {sheet.margin:g} mm    sRGB',14,33,W-28,3.1,GRAY,650,ax=0)
    # Insert the exact production paths at the same coordinates, without any image conversion.
    offx=xx+sheet.b;offy=yy+sheet.b
    for obj in sheet.items:
        ops=[(cmd,*(round(v+(offx if i%2==0 else offy),4) for i,v in enumerate(xy))) for cmd,*xy in obj.ops]
        page.items.append(Shape(obj.layer,ops,obj.fill,obj.stroke,obj.width,obj.name))
    for i in (0,1):
        for j in (0,1):
            tx=offx+i*sheet.w;ty=offy+j*sheet.h
            dx=2*i-1;dy=2*j-1
            p.line([(tx+dx*(sheet.b+1.8),ty),(tx+dx*(sheet.b+7.8),ty)],'#151515',.16)
            p.line([(tx,ty+dy*(sheet.b+1.8)),(tx,ty+dy*(sheet.b+7.8))],'#151515',.16)
    ay=H-33
    # A filled bar gives sharp ends at 0 and 100 mm. No stroke cap can lengthen it.
    p.box(14,ay,100,.28,K)
    for i in range(101):
        t=3.3 if i%10==0 else 2.4 if i%5==0 else 1.1
        p.box(14+min(i,99.83),ay-t,.17,t,K)
    p.label('0',14,ay+2,6,2.7,K,740,ax=0)
    p.label('量取两端外缘，应为 100 mm',24,ay+2,78,2.75,K,740)
    p.label('100',104,ay+2,10,2.7,K,740,ax=1)
    c=palette(cfg)
    for i,color in enumerate(('ink','color','green','gold','blue','paper')):
        p.box(W-70+9.35*i,ay-3.8,9.36,6.6,c[color])
    note=f'印区定位参照 {stock(sheet.w,sheet.h)[0]:g} × {stock(sheet.w,sheet.h)[1]:g} mm 袋身，印厂确认实际位置。' if prod=='tote' else '短线对齐净裁边，图外预留出血。按实际刀模核对。'
    p.label(note,14,H-22,W-28,2.98,GRAY,670,ax=0)
    p.label('用实际大小打印，关闭适合页面。生产请用单张印刷 PDF。',14,H-15,W-90,2.67,S,790,ax=0)
    p.label(sheet.key,W-82,H-15,68,2.7,K,770,ax=1)
    return page.pdf()
def merge(pages):
    dst=PdfWriter()
    for data in pages:
        f=PdfReader(io.BytesIO(data))
        dst.add_page(f.pages[0])
    dst.add_metadata({'/Title':'墨以江岸 / 100% 等比打样与裁切参照','/Subject':'AI生成 · 校样专用 · 请按页面尺寸选择纸张'})
    out=io.BytesIO();dst.write(out)
    return out.getvalue()
