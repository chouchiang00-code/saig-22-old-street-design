"""Four source panels -> bounded, validated, pure shape data. Output is portable across machines."""
from __future__ import annotations
import base64,hashlib,io,json,math,re,zlib
from functools import lru_cache
from pathlib import Path
import xml.etree.ElementTree as ET
from PIL import Image,ImageFilter
import numpy as np
import subprocess, tempfile, sys
from fontTools.svgLib.path import parse_path
from vector import PathPen,extents
from press_ai import RECIPES,IMAGE_MODEL,PROMPT,sha

TRACE_ENGINE='VTracer 0.6.15 / 色版分层 / 轮廓简化'
MAX_RAW=4_000_000
def plain(obj):return json.dumps(obj,separators=(',',':'),ensure_ascii=False).encode()
def separator(im,axis):
    n=im.shape[axis]
    # Prefer a real white gutter close to the centre over slicing through the subject.
    coverage=np.mean(im.min(axis=2)<228,axis=1-axis)
    sm=np.convolve(coverage,np.ones(max(3,n//140))/max(3,n//140),'same')
    i=min(range(round(n*.387),round(n*.613)),key=lambda j:sm[j]+.42*abs(j/n-.5))
    return int(i),float(sm[i])
def regions(im):
    data=np.asarray(im)
    w,h=im.size
    x,s1=separator(data,1);y,s2=separator(data,0)
    if max(s1,s2)>.15:
        # No convincing four-cell separation. Preserve the whole drawing instead of cutting it.
        return [(0,0,w,h)],'保留整幅原画'
    return [(0,0,x,y),(x,0,w,y),(0,y,x,h),(x,y,w,h)],'四格独立取图'
def limited_palette(im,n):
    # Cluster a small copy, retain the fine original outline, drop near-identical anti-alias colours.
    small=im.copy();small.thumbnail((174,174))
    quant=small.quantize(n+7,method=2,dither=0,kmeans=3)
    palette=np.array(quant.getpalette(),dtype=np.float32).reshape(-1,3)
    keep=[np.float32([255,255,255])]
    for count,k in sorted(quant.getcolors(256),reverse=True):
        a=palette[k]
        if min(np.linalg.norm(x-a) for x in keep)>39:
            keep.append(a)
            if len(keep)==n:break
    if len(keep)<2:raise ValueError('有图格为空，请更换更具体的主题再试。')
    if not any(c.mean()<80 for c in keep):
        z=palette[palette.mean(axis=1).argmin()]
        if np.mean(z)<90:keep.append(z)
    colors=Image.new('P',(1,1));colors.putpalette(np.uint8(keep).flatten().tolist())
    return im.quantize(palette=colors,dither=Image.Dither.NONE).convert('RGB')
def vectorize(img,index=0,count=4,reduce=1):
    limit=[628,302,282,433][index] if count==4 else 612
    n=[11,7,7,9][index]
    limit=round(limit*reduce)
    img=img.convert('RGB')
    ink=np.asarray(img).min(axis=2)<216
    # Ignore a few isolated pixels when estimating the outline.
    ys=np.flatnonzero(ink.sum(axis=1)>max(3,.007*img.width));xs=np.flatnonzero(ink.sum(axis=0)>max(3,.007*img.height))
    if min(len(xs),len(ys))<36:raise ValueError('图中空白过多，请更换主题。')
    box=(max(0,int(xs.min())-3),max(0,int(ys.min())-3),min(img.width,int(xs.max())+4),min(img.height,int(ys.max())+4))
    img=img.crop(box)
    img.thumbnail((limit,limit),Image.Resampling.LANCZOS)
    im=limited_palette(img,n)
    if index>0:
        # Guarantee that the light paper is the bottom layer even for a nearly full circular seal.
        pad=max(8,round(max(im.size)*.27))
        alpha=Image.new('RGB',(im.width+2*pad,im.height+2*pad),'white')
        alpha.paste(im,(pad,pad));im=alpha
    # A separate process protects unsaved work from native errors on individual images.
    with tempfile.TemporaryDirectory(prefix="moyi22-trace-") as folder:
        outfile=Path(folder)/'paths.svg'
        im.save(Path(folder)/'source.png','PNG',compress_level=2)
        cmd=[sys.executable,'-I','-B','-X','utf8',str(Path(__file__).resolve().with_name("vector_worker.py")),
             "main" if index==0 else "part"]
        try:
            subprocess.run(cmd,cwd=folder,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,check=True,timeout=22,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if not 10<outfile.stat().st_size<14_000_000:raise ValueError("矢量内容长度异常。")
            svg=outfile.read_bytes()
        except (OSError,subprocess.SubprocessError):
            raise ValueError("矢量提取暂时不可用，原始图稿已留存。") from None
    paths=[]
    for i,el in enumerate(ET.fromstring(svg)):
        if el.tag.split('}')[-1]!='path':continue
        color=el.get('fill').upper()
        tr=el.get('transform','translate(0,0)')
        tx,ty=map(float,re.fullmatch(r'translate\(([-.0-9]+),([-.0-9]+)\)',tr).groups())
        pen=PathPen(None)
        parse_path(el.get('d'),pen)
        ops=[[cmd,*[round((v+(tx if j%2==0 else ty))*10) for j,v in enumerate(xy)]]for cmd,*xy in pen.ops]
        if not ops:continue
        left,top,right,bottom=extents(ops)
        if i==0 and min(int(color[j:j+2],16) for j in (1,3,5))>238 and left<=10 and top<=10:continue
        if max(right-left,bottom-top)<18:continue
        paths.append([color,ops])
    if not paths:raise ValueError('未提取到可用轮廓。')
    return paths
def make_drawing(raw,record):
    if sha(raw)!=record['raw_sha256']:raise ValueError('生成原件与记录不匹配。')
    with Image.open(io.BytesIO(raw)) as im:
        src=im.convert('RGB')
    crops,method=regions(src)
    for scale in (1.,.78,.60):
        try:
            board=[vectorize(src.crop(box),i,len(crops),scale) for i,box in enumerate(crops)]
        except ValueError:
            if len(crops)==1:raise
            crops=[(0,0,*src.size)];method='保留整幅原画'
            board=[vectorize(src,0,1,.76)]
        data=plain(board)
        if len(data)<MAX_RAW and sum(len(ops) for panel in board for color,ops in panel)<52000 and sum(len(p)for p in board)<3500:
            break
    else:raise ValueError('原画细节过多，建议改用更简洁的图案。')
    payload=base64.b64encode(zlib.compress(data,6)).decode()
    ret=dict(receipt=record,crops=[list(box) for box in crops],method=method,engine=TRACE_ENGINE,geometry_sha256=sha(data),paths=payload)
    validate_drawing(ret,record['theme'])
    return ret

@lru_cache(5)
def unpack(payload,digest):
    if not isinstance(payload,str) or not 10<len(payload)<=1550000:raise ValueError('图形参数无效。')
    z=zlib.decompressobj()
    raw=z.decompress(base64.b64decode(payload,validate=True),MAX_RAW+1)
    if not z.eof or z.unused_data or len(raw)>MAX_RAW or digest!=sha(raw):raise ValueError('图形数据校验不符。')
    arr=json.loads(raw)
    if not isinstance(arr,list) or len(arr) not in (1,4):raise ValueError('图层组数不正确。')
    pages=[];npaths=0;ncmd=0
    for panel in arr:
        if not isinstance(panel,list) or not panel:raise ValueError('缺失图块。')
        npaths+=len(panel)
        if npaths>3500:raise ValueError('图块过多。')
        bounds=[]
        for fill,ops in panel:
            if not re.fullmatch('#[0-9A-F]{6}',fill) or not isinstance(ops,list) or not ops or ops[0][0]!='M':
                raise ValueError('图层色值或路径无效。')
            ncmd+=len(ops)
            if ncmd>52000:raise ValueError('图层节点超限。')
            for op in ops:
                if not isinstance(op,list) or not op or len(op)!={'M':3,'L':3,'C':7,'Z':1}.get(op[0],0) or any(type(v)!=int or not -5000<=v<=14000 for v in op[1:]):
                    raise ValueError('图层坐标异常。')
            bounds.append(extents(ops))
        x=min(a[0] for a in bounds);y=min(a[1]for a in bounds)
        w=max(a[2] for a in bounds)-x;h=max(a[3]for a in bounds)-y
        if min(w,h)<20:raise ValueError('图层面积异常。')
        pages.append((panel,(x,y,w,h)))
    return pages
def panels(d):
    return unpack(d['paths'],d['geometry_sha256'])
def validate_drawing(d,theme):
    try:
        if not isinstance(d,dict) or set(d)!={'receipt','crops','engine','method','geometry_sha256','paths'} or d['engine']!=TRACE_ENGINE:
            raise ValueError
        r=d['receipt']
        if not isinstance(r,dict) or set(r)!={'theme','recipe','model','prompt','generated','raw_sha256','ext','pixels','duration_ms'}:
            raise ValueError
        if r['theme']!=theme or r['model']!=IMAGE_MODEL or r['recipe'] not in RECIPES or not re.fullmatch('[0-9a-f]{64}',r['raw_sha256']):
            raise ValueError
        if r['prompt']!=PROMPT.format(theme=theme,recipe=RECIPES[r['recipe']]):raise ValueError
        if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d',r['generated']):raise ValueError
        if r['ext'] not in ('jpg','png','webp') or type(r['duration_ms'])!=int or not 0<=r['duration_ms']<720000:raise ValueError
        if not isinstance(r['pixels'],list) or len(r['pixels'])!=2 or not all(type(i)==int and 0<i<=65535 for i in r['pixels']):raise ValueError
        if not re.fullmatch('[0-9a-f]{64}',d['geometry_sha256']):raise ValueError
        pages=panels(d)
        if len(d['crops'])!=len(pages) or d['method']!={1:'保留整幅原画',4:'四格独立取图'}[len(pages)]:raise ValueError
        for box in d['crops']:
            if len(box)!=4 or any(type(v)!=int or not 0<=v<=r['pixels'][i%2] for i,v in enumerate(box)) or box[0]>=box[2] or box[1]>=box[3]:
                raise ValueError
        return d
    except (TypeError,AttributeError,KeyError,IndexError,ValueError,OverflowError,zlib.error,RecursionError) as e:
        raise ValueError('定制主图与主题不符，或项目校验失败。请重新导入完整 project.json。') from e
