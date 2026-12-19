"""Moyi Press, local-only server and reproducible CLI entry point."""
from __future__ import annotations
import argparse
import base64
import origins,materials,designs
from press_ai import generate_original,RECIPES,SaigError,recent_drawings,restore_original
from tracing import make_drawing
from functools import lru_cache
import gzip
import hashlib
import json
import mimetypes
import os
import sqlite3
from contextlib import closing
import sys
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit

from params import DEFAULT, PRODUCTS, THEMES, PALETTES, VERSION, job_id, motif, stats, validate
from exports import REFERENCES, FIELDS, source_rows, export, mockup, preflight, pretty
from art import artwork
from inspiration import inspire,MOTIFS

ROOT=Path(__file__).resolve().parent
WEB=ROOT/'web'
LOG=Path(os.environ.get('MOYI_LOG_DIR',str(ROOT.parent/'runtime')))/'events.jsonl'
LOCK=threading.Lock()
GATE=threading.BoundedSemaphore(4)
SECRET=__import__('secrets').token_urlsafe(24)
FIXED={'/':'index.html','/app.js':'app.js','/style.css':'style.css','/logo.svg':'logo.svg'}

def log_event(entry):
    try:
        with LOCK:
            LOG.parent.mkdir(exist_ok=True,parents=True)
            if LOG.exists() and LOG.stat().st_size>2_500_000:
                LOG.replace(LOG.with_suffix('.prev.jsonl'))
            with LOG.open('a',encoding='utf-8') as f:
                f.write(json.dumps(entry,ensure_ascii=False)+'\n')
    except OSError:
        print('日志目录不可写；本次结果未落盘。',file=sys.stderr)

GALLERY={'print':'橘猫过早','blue':'银杏江潮','sugar':'松鼠唱片','music':'芦花乐手'}
DB=LOG.with_name('press22.sqlite3')

def init_gallery():
    """Keep the bundled designs current without storing user artwork or prompts."""
    DB.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(DB)) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute('''CREATE TABLE IF NOT EXISTS gallery(
            code TEXT PRIMARY KEY, title TEXT NOT NULL, digest TEXT NOT NULL,
            project TEXT NOT NULL CHECK(json_valid(project)))''')
        conn.execute('''CREATE TABLE IF NOT EXISTS output_counts(
            day TEXT NOT NULL, product TEXT NOT NULL, style TEXT NOT NULL,
            operation TEXT NOT NULL, total INTEGER NOT NULL,
            PRIMARY KEY(day,product,style,operation))''')
        for code,title in GALLERY.items():
            raw=(origins.LIB/(code+'.json')).read_bytes()
            digest=hashlib.sha256(raw).hexdigest()
            conn.execute('''INSERT INTO gallery VALUES(?,?,?,?)
                ON CONFLICT(code) DO UPDATE SET title=excluded.title,
                digest=excluded.digest,project=excluded.project
                WHERE gallery.digest<>excluded.digest OR gallery.title<>excluded.title''',
                (code,title,digest,raw.decode('utf-8')))

def count_output(event):
    if not event.get('ok') or event['route'] not in ('/api/render','/api/export'):return
    try:
        with closing(sqlite3.connect(DB)) as conn, conn:
            conn.execute('''INSERT INTO output_counts VALUES(?,?,?,?,1)
                ON CONFLICT(day,product,style,operation) DO UPDATE SET total=total+1''',
                (event['time'][:10],event['product'],event['style'],event['route']))
    except sqlite3.Error:
        print('本次出稿未计入本机统计。',file=sys.stderr)

@lru_cache(20)
def _art(cfg_str,style,prod):
    cfg=json.loads(cfg_str)
    page=artwork(cfg,style,prod)
    raw=page.pdf()
    report=preflight(page,raw,cfg['products'][prod],cfg['ppi'])
    return dict(key=page.key,lines=page.title_lines,em=page.title_em,
                svg=page.svg(trim=True).decode(),proof=page.svg(proof=True).decode(),
                pdf=raw,inspect=report,stats=stats(cfg['products'][prod],cfg['ppi']))
def render(cfg,style,product,mode='sheet',view='front'):
    if style not in ('A','B','C') or product not in PRODUCTS:raise ValueError('请选择产品与方案。')
    if mode not in ('sheet','collection','products','proof','sources'):
        raise ValueError('请选择有效的预览方式。')
    desc=designs.describe(cfg)
    k=desc['key']
    key=json.dumps(cfg,sort_keys=True,ensure_ascii=False,separators=(',',':'))
    layouts={}
    selection={(s,product) for s in 'ABC'}
    if mode=='products':
        selection|={(style,key) for key in PRODUCTS}
    for s,prod in sorted(selection):
        page=_art(key,s,prod)
        item={k:page[k] for k in ['key','lines','em','stats','svg']}
        item.update(name=desc['names']['ABC'.index(s)],description=desc['descriptions']['ABC'.index(s)])
        if s==style and prod==product:
            item.update(proof=page['proof'],inspect=page['inspect'])
        if mode=='products' and s==style:
            item['stage']=materials.material_note(prod,*item['stats']['trim'])
            item['sample']='data:image/jpeg;base64,'+base64.b64encode(materials.scene(page['pdf'],prod,cfg['products'][prod],view,832)).decode()
        layouts[s+'-'+prod]=item
    return dict(project=cfg,job=job_id(cfg),motif=k,layouts=layouts,design=desc,
                sources=source_rows(cfg,style,product),columns=FIELDS,refs=origins.references(cfg,REFERENCES),
                status=origins.original_info(cfg)[1],rows=sum(len(source_rows(cfg,s,p)) for s in 'ABC' for p in PRODUCTS))
def generate_ai(body,event):
    if not isinstance(body.get('recipe'),str) or body['recipe'] not in RECIPES:
        raise ValueError('请选择定制风格。')
    try:
        raw,r=generate_original(body.get('theme',''),body['recipe'],body.get('consent'))
    except SaigError as exc:
        event.update(code=exc.code,handler='press_ai.generate_original')
        msg={'OFFLINE':'当前以离线模式启动。','BUSY':'图像任务尚未结束，请稍后再试。','NO_KEY':'此设备未配置赛方图像授权。',
             'HTTP_429':'赛方图片额度或频率受限。','HTTP_401':'赛方授权已失效。','TIMEOUT':'本次等待超时，未自动重试。'}.get(exc.code,'未收到可用的图像。')
        raise ValueError(msg+' '+exc.code+'。保留原稿，可用随包作品或本地出稿。') from None
    return prepare_drawing(raw,r,event,False)

def prepare_drawing(raw,r,event,reuse):
    event.update(handler=('本机原件 / tracing.make_drawing' if reuse else 'press_ai.generate_original / tracing.make_drawing'),model=r['model'],receipt_sha=r['raw_sha256'],
                 generation_ms=r['duration_ms'],recipe=r['recipe'])
    try:
        d=make_drawing(raw,r)
    except Exception:
        raise ValueError('原始图片已保存，但暂时未能提取合适的色块，未自动重试。请试用简洁主题或本地绘制。') from None
    event.update(ok=True,trace_sha=d['geometry_sha256'],panels=len(d['crops']))
    return dict(drawing=d,theme=r['theme'],color={'print':'#BB452B','blue':'#254B85','sugar':'#D05146'}[r['recipe']])

def get_config():
    return dict(version=VERSION,defaults=DEFAULT,products=PRODUCTS,colors=PALETTES,motifs=MOTIFS,
                gallery=GALLERY,cloud=os.environ.get('MOYI_OFFLINE')!='1' and bool(os.getenv('SAIG_IMAGE_KEY') or os.getenv('SAIG_API_KEY')),local_token=SECRET)

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0'
    server_version='MoyiPress'
    def log_message(self,*args): pass

    def send(self,body,ctype='application/json; charset=utf-8',status=200,name=None):
        if not isinstance(body,bytes):
            body=json.dumps(body,ensure_ascii=False,separators=(',',':')).encode()
        self.send_response(status)
        self.send_header('Content-Type',ctype)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',
            "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; "
            "object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        if name:
            self.send_header('Content-Disposition',f'attachment; filename="{name}"')
            self.send_header('X-SHA256',hashlib.sha256(body).hexdigest())
        if not name and len(body)>4096 and 'gzip' in self.headers.get('Accept-Encoding',''):
            body=gzip.compress(body,compresslevel=2)
            self.send_header('Content-Encoding','gzip')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def allowed(self):
        port=self.server.server_address[1]
        host=self.headers.get('Host','').lower()
        return host in (f'127.0.0.1:{port}',f'localhost:{port}') and self.headers.get('Origin','http://'+host)=='http://'+host
    def do_GET(self):
        if not self.allowed(): return self.send({'error':'仅限本机访问。'},status=403)
        path=urlsplit(self.path).path
        if path=='/api/config':return self.send(get_config())
        if path.startswith('/api/gallery/') and path.split('/')[-1] in GALLERY:
            with closing(sqlite3.connect(DB)) as conn:
                row=conn.execute('SELECT project FROM gallery WHERE code=?',(path.split('/')[-1],)).fetchone()
            if not row:return self.send({'error':'缺少本机示例。'},status=404)
            item=json.loads(row[0])
            return self.send(validate(item))
        if path=='/api/health':return self.send({'ok':True,'order':22,'version':VERSION})
        if path in FIXED and (WEB/FIXED[path]).is_file():
            f=WEB/FIXED[path]
            return self.send(f.read_bytes(),{'.js':'text/javascript','.css':'text/css','.html':'text/html',
                                             '.svg':'image/svg+xml'}[f.suffix]+'; charset=utf-8')
        self.send({'error':'没有该入口。'},status=404)
    def do_POST(self):
        if not self.allowed():return self.send({'error':'仅允许本机同源操作。'},status=403)
        delivery=self.path=='/api/delivery'
        if delivery and self.headers.get('X-Moyi-Local')!=SECRET:
            return self.send({'error':'页面已过期，请刷新。'},status=403)
        if self.headers.get_content_type()!=('application/zip' if delivery else 'application/json'):
            return self.send({'error':'请发送 JSON 参数。'},status=415)
        if not GATE.acquire(False):return self.send({'error':'正在排版，稍后再试。'},status=429)
        event={'time':datetime.now().astimezone().isoformat(timespec='seconds'),'route':urlsplit(self.path).path[:50],'ok':False}
        start=time.perf_counter()
        try:
            n=int(self.headers.get('Content-Length','0'))
            if delivery:
                from transfer import read_delivery,MAX_ZIP
                if not 0<n<=MAX_ZIP:raise ValueError('请选不大于 96 MB 的交付包。')
                cfg=read_delivery(self.rfile.read(n))
                event.update(job=job_id(cfg),ok=True,handler='transfer.read_delivery')
                return self.send(dict(project=cfg,source=origins.original_info(cfg)[1]))
            if not 0<n<=2_100_000:raise ValueError('请求为空或大于 2.1 MB。')
            body=json.loads(self.rfile.read(n))
            if not isinstance(body,dict):raise ValueError('需要 JSON 对象。')
            if self.path in ('/api/recent','/api/recover'):
                if self.headers.get('X-Moyi-Local')!=SECRET:
                    return self.send({'error':'页面已过期，请刷新。'},status=403)
                if self.path=='/api/recent':
                    rows=recent_drawings()
                    event.update(ok=True,handler='本机原件列表',count=len(rows))
                    return self.send({'items':rows})
                raw,r=restore_original(body.get('id'))
                return self.send(prepare_drawing(raw,r,event,True))
            if self.path=='/api/create':
                if self.headers.get('X-Moyi-Local')!=SECRET:
                    return self.send({'error':'页面已过期，请刷新后重新授权。'},status=403)
                return self.send(generate_ai(body,event))
            if self.path=='/api/inspire':
                if self.headers.get('X-Moyi-Local')!=SECRET:
                    return self.send({'error':'页面已过期，请刷新后确认授权。'},status=403)
                a,b=body.get('kind'),body.get('motif')
                if not all(isinstance(x,str) for x in (a,b)):raise ValueError('请选取赛方灵感模式。')
                result=inspire(a,b,body.get('consent'))
                event.update(handler='inspiration.inspire',**{k:v for k,v in result.items()
                   if k in ('ok','model','motif','usage','image_sha256','code','generation_http')})
                return self.send(result)
            cfg=validate(body.get('project',{}))
            style=body.get('style','A')
            product=body.get('product','postcard')
            kind=body.get('kind','pdf')
            if not all(isinstance(x,str) for x in (product,kind,style)):
                raise ValueError('格式错误，请重新选择产品与方案。')
            if style not in ('A','B','C') or product not in PRODUCTS:raise ValueError('目前仅支持三款产品与三套方案。')
            event.update(job=job_id(cfg),product=product,style=style,dimensions=cfg['products'][product])
            if self.path=='/api/render':
                result=render(cfg,style,product,body.get('mode','sheet'),body.get('view','front'))
                event.update(handler='server.render/art.artwork',ok=True,outputs=len(result['layouts']))
                return self.send(result)
            if self.path=='/api/export':
                out,name,ctype=export(cfg,style,product,kind)
                event.update(handler='exports.export',name=name,ok=True,sha256=hashlib.sha256(out).hexdigest(),bytes=len(out))
                return self.send(out,ctype,name=name)
            self.send({'error':'无此入口。'},status=404)
        except (json.JSONDecodeError,UnicodeError,RecursionError):
            self.send({'error':'参数文件不是可用的 UTF-8 JSON。'},status=400)
        except ValueError as exc:
            self.send({'error':str(exc)[:140]},status=422)
        except (ConnectionAbortedError,ConnectionResetError,BrokenPipeError):
            pass
        except Exception as exc:
            event.update(error=type(exc).__name__)
            self.send({'error':'当前导出无法完成。请复位或换一组规格。'},status=500)
        finally:
            event['ms']=round((time.perf_counter()-start)*1000)
            try:
                log_event(event)
                count_output(event)
            finally:GATE.release()

class PressServer(ThreadingHTTPServer):
    allow_reuse_address=os.name!='nt'

def main():
    parser=argparse.ArgumentParser(description='墨以江岸 · 老街印局')
    parser.add_argument('--port',type=int,default=8222)
    parser.add_argument('--open',action='store_true')
    parser.add_argument('--offline',action='store_true')
    args=parser.parse_args()
    if args.offline:os.environ['MOYI_OFFLINE']='1'
    if not 1024<=args.port<=65535:parser.error('端口范围为 1024 到 65535。')
    import errno
    init_gallery()
    for port in range(args.port,65536,100):
        try:
            server=PressServer(('127.0.0.1',port),Handler)
            break
        except OSError as exc:
            if exc.errno not in (errno.EADDRINUSE,errno.EACCES):raise
    else:raise SystemExit('无可用的本机项目端口。')
    url=f'http://127.0.0.1:{server.server_port}/'
    print('墨以江岸 · 老街印局',url,'   按 Ctrl+C 停止',flush=True)
    if args.open:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
