"""Offline acceptance tests. They do not replace mentor review or a physical proof."""
from __future__ import annotations
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image
import pypdfium2 as pdfium

ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/'app')]
from art import artwork
from vector import extents
from exports import export, package, preflight, digest
from params import validate, PRODUCTS, stats, DEFAULT
from inspiration import inspire, SaigError, _image_bytes
from inspect_pdf import measurement

SIX=[
 ('postcard',148,100,3,154,106,1819,1252),
 ('tote',240,280,3,246,286,2906,3378),
 ('magnet',60,60,3,66,66,780,780),
 ('postcard',150,100,2,154,104,1819,1228),
 ('magnet',60,60,2,64,64,756,756),
 ('postcard',100,148,3,106,154,1252,1819)]

def measure_ink(raw,report):
    """Use the design to locate the footer, then count actual raster rows.

    The crop includes a blank gutter on all sides. A single reverse-safe
    luminance threshold measures both light-on-dark and dark-on-light glyphs.
    Coordinates in the report are in mm from the upper left after trimming.
    """
    with Image.open(io.BytesIO(raw)) as image:
        x,y,w,h=report['ai_bbox_trim_mm']
        b=report['trimbox_mm'][0]
        px_per_mm=report['expected']['ppi']/25.4
        gap=max(2,round(min(.32,h*.065)*px_per_mm))
        region=[round(n*px_per_mm)+pad for n,pad in
            zip([b+x,b+y,b+x+w,b+y+h],[-gap,-gap,gap,gap])]
        footer=image.crop(region).convert('L')
        paper=footer.getpixel((0,0))
        ink=footer.point(lambda v:255 if abs(v-paper)>=90 else 0)
        bounds=ink.getbbox()
        if bounds is None: raise ValueError('右下角未检出标识墨迹。')
        l,t,r,d=bounds
        if min(l,t,ink.width-r,ink.height-d)<1:raise ValueError('墨迹碰到测量外框。')
        box=[l+region[0],t+region[1],r+region[0],d+region[1]]
        return dict(file=report['id']+'.png',sha256=digest(raw),
                    pixels=list(image.size),sample_region=region,ink_bounds=box,
                    ink_px=d-t,short_edge_px=min(image.size),
                    ink_pct=round(100*(d-t)/min(image.size),4))

def mark_cases():
    for i,(prod,w,h,b,*_) in enumerate(SIX):
        for style in 'ABC':
            yield '常用',style,prod,dict(w=w,h=h,bleed=b,safe=4),300
    for prod,w,h,b,s,ppi in [
        ('magnet',40,40,15,6,150),('magnet',40,40,.5,4,600),
        ('postcard',106,40,15,6,300),('postcard',40,106,15,6,300),
        ('tote',500,500,15,25,150)]:
        for style in 'ABC':
            yield '边界',style,prod,dict(w=w,h=h,bleed=b,safe=s),ppi

def measured_marks():
    for label,style,prod,spec,ppi in mark_cases():
        cfg=validate({'products':{prod:spec},'ppi':ppi})
        report=json.loads(export(cfg,style,prod,'report')[0])
        record=measure_ink(export(cfg,style,prod,'png')[0],report)
        yield dict(group=label,style=style,product=prod,spec=spec,ppi=ppi,
                   vector_pct=report['ai_pct_with_bleed'],
                   actual_safety_mm=report['min_safety_mm'],**record)

class PrintChecks(unittest.TestCase):
    def test_ink_with_full_bleed(self):
        marks=list(measured_marks())
        self.assertEqual(len(marks),33)
        for m in marks:
            with self.subTest(print_id=m['file']):
                self.assertGreaterEqual(m['actual_safety_mm'],m['spec']['safe'])
                self.assertGreaterEqual(m['vector_pct'],5.55)
                self.assertGreaterEqual(m['ink_pct'],5.4 if m['group']=='常用' else 5.2)
        for group in ('常用','边界'):
            cases=[m['ink_pct'] for m in marks if m['group']==group]
            print(group,'标识 PNG 实测',len(cases),'件，墨迹高度占含出血短边',min(cases),'% 至',max(cases),'%')

    def test_six_real_prints(self):
        with tempfile.TemporaryDirectory() as d:
            for prod,w,h,b,W,H,px,py in SIX:
                with self.subTest(prod=prod,w=w,b=b):
                    cfg=validate({'products':{prod:dict(w=w,h=h,bleed=b)}})
                    raw,_,_=export(cfg,'A',prod,'pdf')
                    out=Path(d)/'换名后复测.pdf';out.write_bytes(raw)
                    report,_=measurement(out)
                    self.assertEqual(report['dims_mm']['TrimBox'],[w,h])
                    self.assertEqual(report['dims_mm']['BleedBox'],[W,H])
                    self.assertEqual(report['bleed_ltrb_mm'],[b]*4)
                    self.assertEqual((report['images'],report['fonts']),(0,0))
                    png,_,_=export(cfg,'A',prod,'png')
                    with Image.open(io.BytesIO(png)) as im:
                        self.assertEqual(im.size,(px,py))
                        self.assertTrue(all(abs(i-300)<.03 for i in im.info['dpi']))
                    for other in PRODUCTS:
                        if other!=prod:self.assertEqual(cfg['products'][other],DEFAULT['products'][other])
                    print('实测',prod,(w,h),b,'→',(W,H),'mm',(px,py),'px')

    def test_job_assets(self):
        cfg=validate({'theme':'黎黄陂路'})
        with zipfile.ZipFile(io.BytesIO(package(cfg))) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(len([n for n in z.namelist() if n.startswith('印刷PDF/') and n.endswith('.pdf')]),9)
            self.assertEqual(len([n for n in z.namelist() if n.startswith('等比校样/') and n.endswith('.pdf')]),1)
            self.assertEqual(len([n for n in z.namelist() if n.startswith('三套母版/')]),3)
            self.assertEqual(len([n for n in z.namelist() if n.startswith('产品试样/')]),9)
            for n in z.namelist():
                if n.endswith('.svg'):ET.fromstring(z.read(n))
            for ln in z.read('SHA256SUMS.txt').decode().splitlines():
                sha,name=ln.split('  ',1)
                self.assertEqual(sha,digest(z.read(name)))
            rows=list(csv.reader(io.StringIO(z.read('素材来源.csv').decode('utf-8-sig'))))
            self.assertEqual(len({r[0] for r in rows[1:]}),9)
            for r in rows[1:]:
                for n in r[-1].split(' | '):self.assertIn(n,z.namelist())
            self.assertTrue(all(all(r['checks'].values()) for r in json.loads(z.read('preflight.json'))))
            cfg2=validate(json.loads(z.read('project.json')))
            self.assertEqual(cfg,cfg2)
            self.assertEqual(export(cfg2,'A','postcard','pdf')[0],
                         next(z.read(n) for n in z.namelist() if n.endswith('-A-postcard.pdf')))

    def test_long_and_reflow(self):
        text='汉口江滩的芦苇与晚风'
        for n in (8,10,11,18,32,48,64):
            cfg=validate({'theme':text,'title':(text*7)[:n] if n!=10 else '',
                'color':'#315F58','variant':2,'products':{'postcard':{'w':163,'h':103,'bleed':2.5,'safe':6}}})
            reports=json.loads(zipfile.ZipFile(io.BytesIO(package(cfg))).read('preflight.json'))
            self.assertEqual(len(reports),9)
            self.assertTrue(all(''.join(q['title_lines'])==(text*7)[:n] for q in reports))
            self.assertTrue(min(q['title_em_mm'] for q in reports)>=2.45)
            print(f'完整题签 {n} 字 × 9 件，最小字身',min(q['title_em_mm'] for q in reports),'mm')

    def test_redraw_and_margin(self):
        themes=('巴公房子','黎黄陂路','江上落日','春花','云朵','一壶好茶','雨夜','石板铺陈')
        for style in 'ABC':
            keys=[]
            for t in themes:
                cfg=validate({'theme':t,'x':100,'y':-100,'space':15,'variant':7})
                sheet=artwork(cfg,style,'postcard')
                body=[sh.ops for sh in sheet.items if sh.layer[:2] in ('02','03','04')]
                keys.append(digest(json.dumps(body).encode()))
                report=preflight(sheet,sheet.pdf(),cfg['products']['postcard'],300)
                self.assertGreaterEqual(report['min_safety_mm'],4)
                self.assertGreaterEqual(report['ai_bbox_trim_mm'][-1],5)
            self.assertEqual(len(set(keys)),len(themes))

    def test_invalid_values_and_proofs(self):
        for invalid in [{'theme':' '},{'theme':'🍉'},{'title':'一'*65},{'color':'red'},
                 {'products':{'magnet':{'w':62}}},{'products':{'tote':{'bleed':0}}},
                 {'products':{'postcard':{'safe':3}}},{'ppi':float('nan')},{'ppi':-1},
                 {'x':101},{'variant':True},{'unknown':0}]:
            with self.subTest(bad=invalid), self.assertRaises(ValueError):validate(invalid)
        cfg=validate({'theme':'雨 & 茶 <故事>'})
        svg=export(cfg,'B','postcard','svg')[0]
        prf=export(cfg,'B','postcard','proof')[0]
        ET.fromstring(svg);ET.fromstring(prf)
        self.assertNotIn(b'stroke-dasharray',svg)
        self.assertIn(b'stroke-dasharray',prf)
        self.assertIn('AI生成'.encode(),svg)

    def test_offline_and_privacy(self):
        for k in ('text','image'):
            self.assertEqual(inspire(k,'bagong',False)['code'],'CONSENT_REQUIRED')
            with patch.dict(os.environ,{'MOYI_OFFLINE':'1'}):
                self.assertEqual(inspire(k,'bagong',True)['code'],'OFFLINE')
            with self.assertRaises(ValueError):inspire(k,'自由文本',True)
        for u in ('http://example.org/a','https://127.0.0.1/a','https://not-a-vendor.invalid/a'):
            with self.assertRaises(SaigError):_image_bytes({'url':u})
        with patch.dict(os.environ,{'MOYI_OFFLINE':'0'}),patch('inspiration.ask',side_effect=TimeoutError) as fn:
            self.assertEqual(inspire('text','flower',True)['code'],'TIMEOUT')
            self.assertEqual(fn.call_count,1)


    @unittest.skipUnless((ROOT/'app/library/原始凭据').is_dir(),'公开版未附原始生成图')
    def test_model_vector_and_handoff(self):
        from press_ai import recent_drawings,restore_original,generate_original
        import origins
        from transfer import read_delivery
        from tracing import make_drawing
        example=json.loads((ROOT/'app/library/music.json').read_text('utf8'))
        cfg=validate(example)
        receipt=cfg['drawing']['receipt']
        h=receipt['raw_sha256']
        raw=(ROOT/'app/library/原始凭据'/(h+'.'+receipt['ext'])).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),h)
        with tempfile.TemporaryDirectory() as place,patch.dict(os.environ,{'MOYI_LOG_DIR':place,'MOYI_OFFLINE':'1'}):
            self.assertEqual(recent_drawings(),[])
            with self.assertRaises(SaigError):generate_original('白兔','print',True)
            with self.assertRaises(ValueError):generate_original('白兔','print',False)
            with self.assertRaises(ValueError):restore_original('not-a-receipt')
            vector=make_drawing(raw,receipt)
            self.assertEqual(len(vector['crops']),4)
            candidate=validate({**cfg,'drawing':vector})
            self.assertEqual(candidate['title'],'芦花乐手')
            payload=package(candidate)
            with patch.object(origins,'LIB',Path(place)/'empty-library'):
                self.assertIsNone(origins.original_info(candidate)[0])
                got=read_delivery(payload)
                self.assertEqual(got,candidate)
                external,status=origins.original_info(got)
                self.assertIn('外部导入',status)
                self.assertEqual(external.read_bytes(),raw)
                self.assertEqual(recent_drawings(),[])
                with self.assertRaises(ValueError):read_delivery(b'not a zip')
                with zipfile.ZipFile(io.BytesIO(payload)) as before:
                    out=io.BytesIO()
                    with zipfile.ZipFile(out,'w') as edited:
                        for key in ('project.json','SHA256SUMS.txt','依据/AI生成原始凭据.zip'):
                            edited.writestr(key,b'{}' if key=='project.json' else before.read(key))
                    with self.assertRaises(ValueError):read_delivery(out.getvalue())

    def test_material_and_gallery(self):
        import origins
        from materials import stage_data
        for src in ('print','blue','music','sugar'):
            cfg=validate(json.loads((origins.LIB/(src+'.json')).read_text('utf8')))
            raw,detail=origins.original_info(cfg)
            self.assertTrue(cfg['drawing']['paths'])
            if raw is not None:
                self.assertEqual(hashlib.sha256(raw.read_bytes()).hexdigest(),cfg['drawing']['receipt']['raw_sha256'])
            else:
                self.assertIn('未在本机核实', detail)
        for name in PRODUCTS:
            for suffix in ('','-detail'):
                self.assertEqual(stage_data(name+suffix)['uv_precision'],16)


if __name__=='__main__':
    unittest.main(verbosity=2)
