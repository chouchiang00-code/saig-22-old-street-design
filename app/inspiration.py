"""Explicit, one-shot SAIG requests. Only public, enumerated motifs can leave this machine."""
from __future__ import annotations

import base64
import hashlib
import http.client
import io
import ipaddress
import json
import os
import re
import socket
import ssl
import threading
import time
from datetime import datetime
from urllib.parse import urlsplit

from PIL import Image
from saig_client import SaigError, ask, _credential

IMAGE_MODEL='qwen-image-3.0-pro'
TEXT_MODEL='qwen4-max'
MOTIFS = {
    'bagong': '巴公房子的红砖、弧形窗洞与金属曲栏',
    'lane': '黎黄陂路上的梧桐、石板路与街角咖啡馆',
    'river': '江岸水波、渡船与落日',
    'flower': '花朵与枝叶的四季变化',
    'tea': '茶叶、杯盏与缭绕蒸汽',
    'rain': '雨滴、街灯与水面倒影',
    'tile': '江岸街巷的几何花砖与回纹',
    'cloud': '江城的云朵、风与飞鸟',
}
_TEXT_FORMAT = ('为以下公开主题设计老街版画的配色和一句短题签。不要写史实、地名、人名、商标。'
 '以纯 JSON 对象输出，键 title 为4到8个汉字的原创短题签，note 为25字内中文配色建议，'
 'color 为中深饱和色 #RRGGBB。只给 JSON。主题为')
_IMAGE_FORMAT = ('以这组元素的韵律为灵感，创作一张原创平涂抽象装饰纹样，色块大方，'
 '丝印版画质感，用三至五种明暗分明的自然色。画面不含品牌、人物、真实建筑、文字。'
 '仅用于研究配色。元素为')
_GATE = threading.Lock()

def _image_bytes(item: dict) -> bytes:
    limit = 18*1024*1024
    if item.get('b64_json'):
        data = base64.b64decode(item['b64_json'], validate=True)
    else:
        url = urlsplit(item['url'])
        if not url.hostname or url.scheme!='https' or url.port not in (443, None) or url.username or url.password:
            raise SaigError('UNSAFE_IMAGE_LOCATION','图片地址需复核。')
        # Only a signed response of the competition service can reach here.
        # Some local DNS proxies give every public host an RFC 2544 address.
        # Limit that case to the contest gateway and the image provider's own CDN.
        proxy_vendor = url.hostname.endswith(('.markyin.com','.alicdn.com')) or bool(
            re.fullmatch(r'(?:dashscope-[\w-]+|alidocs)\.oss[-\w]*\.aliyuncs\.com',url.hostname))
        if not proxy_vendor:
            raise SaigError('UNSAFE_IMAGE_LOCATION','图片来源域名不在赛方和图像供应商清单中。')
        proxy_net = ipaddress.ip_network('198.18.0.0/15')
        addresses = [ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(url.hostname,443)]
        if not addresses or not all(a.is_global or (proxy_vendor and a in proxy_net) for a in addresses):
            raise SaigError('UNSAFE_IMAGE_LOCATION','不访问内网图片。')
        conn = http.client.HTTPSConnection(url.hostname,timeout=25,context=ssl.create_default_context())
        try:
            conn.request('GET', url.path + ('?'+url.query if url.query else ''))
            response = conn.getresponse()
            if response.status!=200:
                raise SaigError('IMAGE_DOWNLOAD_'+str(response.status),'无法获取灵感稿。')
            data=response.read(limit+1)
        finally:
            conn.close()
    if not data or len(data)>limit:
        raise ValueError
    return data

def _generate(motif: str) -> dict:
    key = _credential(os.environ.get('SAIG_IMAGE_KEY') or None)
    payload = json.dumps(dict(model=IMAGE_MODEL,prompt=_IMAGE_FORMAT+MOTIFS[motif],
                              n=1,stream=False,response_format='url')).encode()
    conn = http.client.HTTPSConnection('llm.markyin.com', timeout=165, context=ssl.create_default_context())
    try:
        conn.request('POST','/v1/images/generations',payload,
                     {'Authorization':'Bearer '+key,'Content-Type':'application/json; charset=utf-8'})
        response=conn.getresponse()
        if response.status!=200:
            raise SaigError(f'HTTP_{response.status}','请核对比赛图片权限及额度。')
        body=json.loads(response.read(25*1024*1024))
    finally:
        conn.close()
    raw=_image_bytes(body['data'][0])
    with Image.open(io.BytesIO(raw),formats=('PNG','JPEG','WEBP')) as img:
        if img.width*img.height>24_000_000:
            raise ValueError
        dims=img.size
        img.thumbnail((400,400))
        rgb=img.convert('RGB')
        colors=rgb.quantize(7).convert('RGB').getcolors(16)
        colors=sorted(colors,key=lambda c:-c[0])
        keep=[c for n,c in colors if 45<sum(c)/3<180 and max(c)-min(c)>=24]
        if not keep:
            keep=[c for n,c in colors]
        color='#%02X%02X%02X'%keep[0]
        preview=io.BytesIO()
        rgb.save(preview,format='JPEG',quality=88)
        return dict(color=color,note='只取配色供选用，灵感图不进入印刷稿。',title='',
                    image_sha256=hashlib.sha256(raw).hexdigest(),size=list(dims),
                    preview='data:image/jpeg;base64,'+base64.b64encode(preview.getvalue()).decode())

def _ideas(motif: str) -> dict:
    response=ask(_TEXT_FORMAT+MOTIFS[motif],order=22,allow_cloud=True,model=TEXT_MODEL,timeout=40)
    text=response['text']
    data=json.loads(text[text.index('{'):text.rindex('}')+1])
    color,title,note=(data[x] for x in ('color','title','note'))
    if (not re.fullmatch('#[A-Fa-f0-9]{6}',color)
        or not re.fullmatch('[\u3400-\u9fff]{3,10}',title)
        or not re.fullmatch(r'[\u3400-\u9fffA-Za-z0-9#，、；。：“”「」【】（）《》·,. /%-]{1,64}',note)):
        raise ValueError
    return dict(color=color.upper(),title=title,note=note,usage=response.get('usage',{}))

def inspire(kind: str, motif: str, consent: bool) -> dict:
    if kind not in ('text','image') or motif not in MOTIFS:
        raise ValueError('请先选择可公开的灵感主题。')
    model = IMAGE_MODEL if kind=='image' else TEXT_MODEL
    packet=dict(ok=False,order=22,model=model,motif=motif,public_terms=MOTIFS[motif],
                time=datetime.now().astimezone().isoformat(timespec='seconds'),mode='本地原创矢量')
    if consent is not True:
        return dict(packet,code='CONSENT_REQUIRED',ms=0)
    if not _GATE.acquire(False):
        return dict(packet,code='BUSY',ms=0)
    start=time.perf_counter()
    try:
        if os.environ.get('MOYI_OFFLINE')=='1':
            raise SaigError('OFFLINE','离线模式')
        result= _generate(motif) if kind=='image' else _ideas(motif)
        packet.update(result,ok=True,mode='SAIG 图片取色' if kind=='image' else 'SAIG 题签与配色')
    except SaigError as e:
        packet['code']=e.code
        if e.code.startswith(('UNSAFE_IMAGE_LOCATION','IMAGE_DOWNLOAD_')):
            packet['generation_http']=200
    except TimeoutError:
        packet['code']='TIMEOUT'
    except (OSError,http.client.HTTPException):
        packet['code']='NETWORK'
    except (KeyError,IndexError,TypeError,ValueError,Image.DecompressionBombError):
        packet['code']='UNUSABLE_RESPONSE'
    finally:
        _GATE.release()
        packet['ms']=round((time.perf_counter()-start)*1000)
    return packet
