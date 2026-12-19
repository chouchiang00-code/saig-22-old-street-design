"""Validated production downloads and traceable local project packs."""
from __future__ import annotations
import csv
import hashlib
import io
import json
import math
import re
import threading
import zipfile
from functools import lru_cache
from html import escape
from pathlib import Path

from pypdf import PdfReader
import pypdfium2 as pdfium
from PIL import PngImagePlugin

from art import artwork
from params import PRODUCTS, THEMES, VERSION, job_id, motif, seed, stats
from vector import extents, FONT_PATH

import materials,press_proof,origins
from designs import describe
from vector import ICC_BYTES
PRINT_LOCK=materials.PDF_LOCK
# PDFium is not safe to call concurrently from multiple Python threads.

REFERENCES={
 'bagong':[('武汉市政府 · 百年巴公房子变身酒店对外开放，2024-12-06，三层清水红砖、圆形穹顶与门廊',
            'https://www.wuhan.gov.cn/sy/whyw/202412/t20241206_2494358.shtml'),
           ('武汉市政府 · 百年里份“活”成城市顶流，2026-06-12，三角转角和红色穹顶',
            'https://www.wuhan.gov.cn/sy/whyw/202606/t20260612_2776504.shtml'),
           ('江岸区政府 · 汉口之心 美好江岸，2021-03-10，转角三角地带',
            'https://www.jiangan.gov.cn/jaxxw/jagk/zstz/zsdt/202103/t20210310_1647435.shtml')],
 'lane':[('武汉市商务局 · 黎黄陂路的奇妙一天，2022-10-04，石板路与咖啡店',
          'https://sw.wuhan.gov.cn/xwdt/mtbd/202210/t20221004_2052136.shtml'),
         ('武汉市商务局 · 老旧街区“古今对话”，2025-12-09，梧桐与街景',
          'https://sw.wuhan.gov.cn/xwdt/gzdt/202512/t20251209_2692087.shtml')]
}
FONT_FAQ='https://openfontlicense.org/ofl-faq/'
AI_MARK='成品右下角「AI生成」专层，设计字面高为含出血画布短边的 5.6%，最低 2.7 mm，另留安全边。'
CREDIT={'local':'本地输入与代码配色','text':'采用过赛方 qwen4-max 题签或配色',
        'image':'采用过 qwen-image-3.0-pro 配色建议，无图像嵌入',
        'both':'采用过 qwen4-max 及 qwen-image-3.0-pro 建议，无图像嵌入'}
PAIR=(('A','postcard'),('B','tote'),('C','magnet'))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def font_sha():
    return origins.font_digest()
def source_rows(cfg,style,product):
    key=f'{job_id(cfg)}-{style}-{product}'
    return origins.individual(cfg,style,product,REFERENCES,AI_MARK,CREDIT[cfg['credit']],master_name(key,style,product))

FIELDS=['作品 ID','产品','方案','资产编号','用途','作者或工具','出处或原件','权属依据与边界','修改与生成记录','标识位置','对应文件']

def records(cfg):
    return [row for style in 'ABC' for p in PRODUCTS for row in source_rows(cfg,style,p)]

def csv_file(cfg):
    out=io.StringIO(newline='')
    wr=csv.writer(out)
    wr.writerow(FIELDS)
    for row in records(cfg):
        wr.writerow(["'"+s if s.lstrip().startswith(('=','@','-','+')) else s for s in row])
    return out.getvalue().encode('utf-8-sig')

def print_png(sheet,raw,ppi):
    # Render from the vector page at the requested physical resolution. No interpolation.
    from params import pixels
    w,h=pixels(sheet.W,ppi),pixels(sheet.H,ppi)
    if w*h>43_000_000:
        raise ValueError('PNG 超过 4300 万像素，请改用不受该限制的矢量 PDF，或降低 PPI。')
    with PRINT_LOCK, pdfium.PdfDocument(raw) as doc:
        page=doc[0]
        bmp=page.render(scale=ppi/72)
        if bmp.width<w or bmp.height<h or bmp.width>w+1 or bmp.height>h+1:
            raise RuntimeError('位图尺寸与印刷计算不符。')
        raster=bmp.to_pil().crop((0,0,w,h))
        stream=io.BytesIO()
        metadata=PngImagePlugin.PngInfo()
        metadata.add_itxt('Description','AI生成 · '+sheet.key+' · 含出血矢量光栅化样稿')
        raster.save(stream,format='PNG',icc_profile=ICC_BYTES,dpi=(ppi,ppi),pnginfo=metadata)
        page.close()
    return stream.getvalue()

def preflight(sheet,raw,prod,ppi):
    doc=PdfReader(io.BytesIO(raw))
    if len(doc.pages)!=1:
        raise ValueError('印刷文件应为单页。')
    page=doc.pages[0]
    def box(b):
        return [round(float(v)*25.4/72,4) for v in b]
    trim=box(page.trimbox)
    bleed=box(page.bleedbox)
    media=box(page.mediabox)
    b=prod['bleed']
    expected=stats(prod,ppi)
    calc_trim=[b,b,b+prod['w'],b+prod['h']]
    calc_bleed=[0,0,*expected['bleed_box']]
    def agree(x,y):
        return max(abs(n-m) for n,m in zip(x,y))<.003
    resources=page['/Resources']
    content=page.get_contents().get_data()
    dims=[]
    for shape in sheet.items[1:]:
        x0,y0,x1,y1=extents(shape.ops)
        dims.append(min(x0,y0,sheet.w-x1,sheet.h-y1)-shape.width/2)
    border=min(dims)
    # The entire scene is tested conservatively with Bézier control points, not just titles.
    missing_fonts=bool(resources.get('/Font')) or bool(re.search(rb'\b(?:Tj|TJ|Tf)\b',content))
    image_count=sum(v.get_object().get('/Subtype')=='/Image' for v in resources.get('/XObject',{}).values())
    opaque=not resources.get('/ExtGState') and not resources.get('/SMask')
    full=extents(sheet.items[0].ops)
    shapes=[extents(sh.ops) for sh in sheet.items if sh.name.startswith('AI生成 / ')]
    ai_height=min((bottom-top for left,top,right,bottom in shapes),default=0.)
    full_ratio=ai_height/min(sheet.W,sheet.H)
    rgbprofile=resources.get('/ColorSpace',{}).get('/DefaultRGB')
    icc=bool(rgbprofile and rgbprofile[0]=='/ICCBased' and rgbprofile[1].get_object().get_data()==ICC_BYTES)
    proof={
        'sRGB配置':icc,'最小描边':all(not sh.width or sh.width>=sheet.min_stroke-.0001 for sh in sheet.items),
        '裁切坐标':agree(trim,calc_trim),'四边出血':agree(bleed,calc_bleed) and agree(media,calc_bleed),
        '背景满版':agree(full,[-b,-b,sheet.w+b,sheet.h+b]),
        '安全边':border+0.005>=prod['safe'],'题签转曲':not missing_fonts and sheet.title_em>=2.45,
        '无位图':not image_count,'无透明组':opaque,'RGB':b' rg' in content and b' k\n' not in content,
        'AI标识':len(shapes)==3 and full_ratio>=.055,
    }
    report=dict(id=sheet.key,expected=expected,trimbox_mm=trim,bleedbox_mm=bleed,mediabox_mm=media,
                min_safety_mm=round(border,3),min_stroke_mm=min(v.width for v in sheet.items if v.width),
                title_lines=sheet.title_lines,title_em_mm=sheet.title_em,ai_bbox_trim_mm=[round(x,3) for x in sheet.ai_rect],
                ai_min_outline_mm=round(ai_height,4),ai_pct_with_bleed=round(full_ratio*100,3),
                ai_pct_trim=round(ai_height/min(sheet.w,sheet.h)*100,3),
                color='sRGB / ICCBased DefaultRGB',icc_sha256=digest(ICC_BYTES),press_proof=press_proof.placement(sheet),bitmaps=image_count,transparency=not opaque,font_resources=bool(resources.get('/Font')),
                checks=proof,notes=sheet.notes,sha256=digest(raw),bytes=len(raw))
    if not all(proof.values()):
        failures='、'.join(k for k,v in proof.items() if not v)
        raise ValueError(f'印前检查未通过（{failures}），请调整留白或产品规格。')
    return report

def mockup(sheet,product,view='front',side=0,raw=None):
    return materials.scene(raw or sheet.pdf(),product,{'w':sheet.w,'h':sheet.h,'bleed':sheet.b},view,side)

def master_name(key,style,product):
    return ('三套母版/' if (style,product) in PAIR else '尺寸适配/')+key+'.svg'

def summary(reports,cfg):
    rows=[]
    for r in reports:
        t,b=r['trimbox_mm'],r['bleedbox_mm']
        wh=lambda a: ' × '.join(f'{(a[i+2]-a[i]):.2f}' for i in range(2))
        rows.append(f'''<tr><td>{r['id'].split('-',2)[-1]}</td><td>{wh(t)}</td><td>{wh(b)}</td>
        <td>{r['min_safety_mm']:.2f}</td><td>{r['min_stroke_mm']:.2f}</td>
        <td>{' × '.join(map(str,r['expected']['pixels']))}</td><td>{' / '.join(escape(v) for v in r['title_lines'])}</td>
        <td>{r['ai_bbox_trim_mm'][3]:.2f}</td></tr>''')
    return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>印前检查 · {job_id(cfg)}</title>
    <style>body{{font:15px/1.7 "Microsoft YaHei",sans-serif;color:#153d39;margin:5% auto;max-width:1170px;padding:0 2%}}
    h1{{font-family:"Noto Serif SC",serif}}table{{width:100%;border-collapse:collapse}}th,td{{padding:.65em;text-align:left;border-bottom:1px solid #d4dcd5}}th{{background:#193b3f;color:white}}
    td:first-child{{font-family:monospace}} p{{max-width:77em}}@page{{size:A4 landscape;margin:12mm}}@media print{{body{{margin:0;font-size:10pt}}}}</style>
    <body><strong>墨以江岸　 /　 {job_id(cfg)}　 /　 AI生成</strong>
    <h1>{escape(cfg["theme"])}　印前检查</h1>
    <p>从 {len(reports)} 份单页 PDF 回读 PDF 框值，单位均为 mm。末列为矢量标识设计字面高，按含出血短边的 5.6% 设置，最低 2.7 mm。题签已转曲，无位图、透明组或字体资源，使用嵌入的 sRGB 色彩配置。</p>
    <table><thead><tr><th>方案与产品</th><th>净尺寸</th><th>含出血</th><th>安全边实测下界</th><th>最小描边</th><th>{cfg['ppi']} PPI 像素</th><th>题签行</th><th>标识高</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table>
    <p>postcard 为明信片，tote 为帆布袋印区而非袋身，magnet 为方形冰箱贴。生产请用「印刷PDF」。请按实际大小输出。描边不含闭合字形与填色细节，成品字高、细线和织物还需打样。</p>
    <p>含出血背景铺满 MediaBox，TrimBox 为成品。可见内容按路径控制点外包框并计入描边半宽保守测算。预检不等同于印厂签样，尚未转换 CMYK。下单前确认模板、刀模、基材、专色与 ICC 曲线。分项结果及摘要见 preflight.json。</p>
    </body></html>'''.encode()

def pretty(data):
    return json.dumps(data,ensure_ascii=False,indent=2).encode()

def package(cfg,styles='ABC'):
    files={'project.json':pretty(cfg),'素材来源.csv':csv_file(cfg)}
    reports=[];proofs=[]
    for style in styles:
        for product in PRODUCTS:
            sheet=artwork(cfg,style,product)
            pdf=sheet.pdf()
            report=preflight(sheet,pdf,cfg['products'][product],cfg['ppi'])
            reports.append(report)
            files['印刷PDF/'+sheet.key+'.pdf']=pdf
            files[master_name(sheet.key,style,product)]=sheet.svg()
            files['产品试样/'+sheet.key+'.jpg']=mockup(sheet,product,raw=pdf)
            proofs.append(press_proof.proofpage(sheet,cfg,style,product))
    files[origins.PROOF_FILE]=press_proof.merge(proofs)
    origins.evidence(cfg,files,styles)
    data=describe(cfg)
    files['印前检查.html']=summary(reports,cfg)
    files['preflight.json']=pretty(reports)
    files['生成记录.json']=pretty(dict(project=job_id(cfg),version=VERSION,method='SAIG 图片原创、分色描摹、矢量排版' if cfg.get('drawing') else 'AI 辅助原创程序绘图，非摄影或测绘复原',
         seed=seed(cfg),source_of_words_and_colors=CREDIT[cfg['credit']],motif=data['key'],elements=data['elements'],
         metadata_note='配色与题签来源随项目保存，导入的记录由提供方声明。云端调用凭证以实际日志为准。',
         model_image_used_in_print=bool(cfg.get('drawing')),drawing_source=origins.GRAPHICS,program=sorted(f.name for f in Path(__file__).parent.glob('*.py')),
         code_sha256={path.name:digest(path.read_bytes()) for path in sorted(Path(__file__).parent.glob('*.py'))},
         font_sha256=font_sha(),mark=AI_MARK,checks='预检只作内部校样，非印厂签样或认证。'))
    files['印厂交接.txt']=('只将「印刷PDF」作为 RGB 生产样稿，按实际大小打印，禁止适合页面。\n'
        '三套母版及尺寸适配都为可编辑分层 SVG，标题已转曲。请在老街印局导入 project.json 改字、调色、复做。\n'
        '产品试样采用 Blender 场景与裁切图套印，仅作效果预览。等比校样含纸张规格、100 mm 标尺与裁切线，测量时关闭缩放。\n'
        '核对印厂模板、出血、刀模、袋身和实际印区、底色与工艺、最小线宽及 ICC。未做 CMYK 转换与实体打样。\n'
        '素材来源记录与生成记录请随稿保留；权属不清的题签请勿投入商用，成品保留右下角 AI生成 标识。\n').encode('utf-8-sig')
    files['SHA256SUMS.txt']=('\n'.join(digest(v)+'  '+k for k,v in sorted(files.items()))+'\n').encode()
    result=io.BytesIO()
    with zipfile.ZipFile(result,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,content in files.items():z.writestr(name,content)
    return result.getvalue()

def export(cfg,style,product,kind):
    if style not in ('A','B','C') or product not in PRODUCTS:raise ValueError('无效的方案或产品。')
    if kind=='zip': return package(cfg),job_id(cfg)+'-print.zip','application/zip'
    if kind=='csv': return csv_file(cfg),job_id(cfg)+'-sources.csv','text/csv; charset=utf-8'
    if kind=='project': return pretty(cfg),'project.json','application/json'
    sheet=artwork(cfg,style,product)
    raw=sheet.pdf()
    report=preflight(sheet,raw,cfg['products'][product],cfg['ppi'])
    if kind=='pdf': return raw,sheet.key+'.pdf','application/pdf'
    if kind=='report': return pretty(report),sheet.key+'-check.json','application/json'
    if kind=='svg': return sheet.svg(),sheet.key+'.svg','image/svg+xml'
    if kind=='proof':return sheet.svg(proof=True),sheet.key+'-proof.svg','image/svg+xml'
    if kind in ('preview','detail'):
        view='detail' if kind=='detail' else 'front'
        return mockup(sheet,product,view,raw=raw),sheet.key+'-'+view+'.jpg','image/jpeg'
    if kind=='press':return press_proof.proofpage(sheet,cfg,style,product),sheet.key+'-1to1.pdf','application/pdf'
    if kind=='png':return print_png(sheet,raw,cfg['ppi']),sheet.key+'.png','image/png'
    raise ValueError('请选择要导出的文件格式。')
