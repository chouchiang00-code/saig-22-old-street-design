"""Place a rasterization of the actual TrimBox on a Cycles UV pass. Never used for print."""
from __future__ import annotations
import io,json,threading,hashlib
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import pypdfium2 as pdfium
from vector import FONT_PATH

STAGES=Path(__file__).resolve().parent/'stages'
PDF_LOCK=threading.RLock()
STAGE_LOCK=threading.RLock()
NAMES={'postcard':'棉纸明信片','tote':'本色帆布袋','magnet':'亮面磁贴'}
def stock(w,h):
    # The print area never changes or gets stretched to fit a garment.
    # A larger custom SKU reserves 30 mm each side and 50 mm at the mouth.
    return max(360,w+60),max(400,h+100)
def material_note(kind,w,h):
    if kind=='tote':
        sw,sh=stock(w,h)
        return f'袋身示意 {sw:g} × {sh:g} mm，印区 {w:g} × {h:g} mm，顶部预留约 {(sh-h)*.5+sh*.026:g} mm。'
    if kind=='postcard':
        return f'纸张净尺寸 {w:g} × {h:g} mm，棉纸卡叠放。'
    return f'贴面净尺寸 {w:g} × {h:g} mm，亮面包边与磁性背板另计。'
def stage_key(kind,view):
    if kind not in NAMES or view not in ('front','detail'):raise ValueError('请选择可用的样机视角。')
    return kind+('-detail' if view=='detail' else '')
@lru_cache(9)
def stage_data(key):
    p=STAGES/key
    data=json.loads((p/'map.json').read_text('utf8'))
    assert data['stage']==key
    for name,expect in data['sha256'].items():
        if name not in ('alpha.png','gloss.png','stage.jpg','x.png','y.png') or hashlib.sha256((p/name).read_bytes()).hexdigest()!=expect:
            raise ValueError('样机校验未通过，请重新解压完整项目。')
    return data
def read_surface(raw,w,h,b,px):
    scale=min(3200,px*1.7)/max(w,h)*25.4/72
    with PDF_LOCK,pdfium.PdfDocument(raw) as doc:
        page=doc[0]
        # All positions are from the printer PDF, including custom and fractional bleed.
        bmp=page.render(scale=scale,rev_byteorder=True)
        im=bmp.to_pil().convert('RGB')
        ox=scale*b*72/25.4
        q=scale*72/25.4
        tx=round(w/max(w,h)*px);ty=round(h/max(w,h)*px)
        im=im.resize((max(4,tx),max(4,ty)),Image.Resampling.LANCZOS,box=(ox,ox,ox+w*q,ox+h*q))
        bmp.close();page.close()
    return np.asarray(im)
def _crop(path,rect,buf):
    with Image.open(path) as f:
        f.load()
        if buf is None:return f.convert('RGB')
        if buf=='stage':return f.crop(rect).convert('RGB')
        return np.asarray(f,dtype=np.float32)/buf
def _sample(tex,x,y):
    # Bilinear sampling after the print texture has been properly low-pass filtered.
    h,w=tex.shape[:2]
    fx=np.clip(x*w-.5,0,w-1.0001);fy=np.clip(y*h-.5,0,h-1.0001)
    i=fx.astype(np.int32);j=fy.astype(np.int32)
    sx=(fx-i.astype(np.float32))[...,None];sy=(fy-j.astype(np.float32))[...,None]
    return ((1-sx)*tex[j,i]+sx*tex[j,i+1])*(1-sy)+((1-sx)*tex[j+1,i]+sx*tex[j+1,i+1])*sy
@lru_cache(5)
def label_font(px):
    f=ImageFont.truetype(str(FONT_PATH),px)
    try:f.set_variation_by_axes([700])
    except (OSError,ValueError):pass
    return f
def stamp(im,kind):
    # Separately mark the 3D visualisation; the design itself already has an outlined mark.
    w,h=im.size
    fs=int(w*.059);padding=round(fs*.31);y=h-2*padding-fs-4
    f=label_font(fs);s='AI生成'
    dr=ImageDraw.Draw(im,'RGBA')
    box=dr.textbbox((0,0),s,font=f)
    starts=(w-box[2]-3*padding,y)
    dr.rounded_rectangle((starts[0],y-3,w-padding,h-padding),radius=round(.28*fs),fill=(19,38,34,194))
    dr.text((starts[0]+padding,y+padding*.4-box[1]),s,font=f,fill='#FFFEF7')
@lru_cache(24)
def _raster(raw,kind,slots,view,side):
    w,h,b=slots
    key=stage_key(kind,view)
    info=stage_data(key);r=info['rect'];path=STAGES/key
    im=_crop(path/'stage.jpg',r,None)
    base=im.crop(r)
    ww,hh=base.size
    x=_crop(path/'x.png',r,65535);y=_crop(path/'y.png',r,65535)
    alpha=_crop(path/'alpha.png',r,255);spec=_crop(path/'gloss.png',r,255)
    if kind=='tote':
        sw,sh=stock(w,h)
        # Map the face around the cloth centre, never over the rolled hem.
        sx,sy=w/sw,h/sh
        tx=(x-.5)/sx+.5;ty=(y-.526)/sy+.5
    elif kind=='postcard':
        sx=min(1.,w/h/1.48);sy=min(1.,h/w*1.48)
        tx=(x-.5)/sx+.5;ty=(y-.5)/sy+.5
    else:
        sx=sy=1;tx=x;ty=y
    mask=(tx>=0)&(tx<=1)&(ty>=0)&(ty<=1)&(alpha>.004)
    px=max(320,min(2000,int(max(sx*ww,sy*hh)*1.16)))
    tex=read_surface(raw,w,h,b,px)
    out=np.array(base)
    if kind=='postcard' and min(sx,sy)<.995:
        # A second, differently-sized stock sheet is resting on the original 148×100 stack.
        blurred=Image.fromarray(mask.astype('uint8')*255).filter(ImageFilter.GaussianBlur(max(1,ww*.009)))
        gain=np.asarray(blurred,dtype=np.float32)[:, :, None]*.00175
        out=np.uint8(out*(1-gain))
    for i in range(0,hh,168):
        sl=slice(i,min(i+168,hh))
        orig=out[sl].astype(np.float32)/255
        col=_sample(tex,tx[sl],ty[sl])/255
        reflection=(spec[sl]*spec[sl])[...,None]
        fac=alpha[sl][...,None]*mask[sl][...,None]
        if kind=='tote':
            # Unprinted ivory behaves as natural cotton. Warp and weft run along the UV curves.
            u=x[sl];v=y[sl]
            weave=(.033*np.cos(2*np.pi*189*u)*np.cos(2*np.pi*227*v)+
                    .022*np.sin(2*np.pi*227*u+.1*np.sin(6*v))+.012*np.sin(2*np.pi*298*v))
            grain=np.random.default_rng(823+i).normal(0,.016,u.shape).astype(np.float32)
            raised=((u>.018)&(u<.982)&(v>.087)&(v<.982))*(alpha[sl]>.8)
            orig=orig*(1+(weave+grain)*raised)[...,None]
            color=np.minimum(1.,col/np.float32([.96,.922,.852]))*.96+.04
            printed=orig*color+np.minimum(.032,reflection)*.36
        else:
            # Divide reflected light from the diffuse layer before tinting, then add it back.
            glint=np.minimum(.215 if kind=='magnet' else .022,reflection)
            origin=orig**2.2
            printed=(np.maximum(0,origin-glint)*col**2.2+glint)**(1/2.2)
            if kind=='postcard':
                speck=np.random.default_rng(177+i).normal(0,.009,mask[sl].shape).astype('float32')
                printed+=speck[...,None]
        out[sl]=np.uint8(np.clip((1-fac)*orig+fac*printed,0,1)*255+.5)
    im.paste(Image.fromarray(out),r)
    if side and im.width>side:im.thumbnail((side,side),Image.Resampling.LANCZOS)
    stamp(im,kind)
    target=io.BytesIO()
    im.save(target,format='JPEG',quality=94 if side else 97,subsampling=0,
            comment=('MOYI • AI生成 • Blender / UV surface mockup • not a print file / '+hashlib.sha256(raw).hexdigest()).encode())
    return target.getvalue()
def scene(raw,kind,prod,view='front',side=0):
    # Bound working memory even under concurrent UI refresh and ZIP download.
    with STAGE_LOCK:
        return _raster(raw,kind,(prod['w'],prod['h'],prod['bleed']),view,side)
