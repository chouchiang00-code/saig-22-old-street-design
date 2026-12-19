"""Independent single-page PDF reader: no imports from the press, templates or job JSON."""
from __future__ import annotations
import argparse
import base64
import hashlib
import html
import io
import json
from pathlib import Path
import webbrowser
import pypdfium2 as pdfium
from pypdf import PdfReader

def measurement(pdf_path: Path):
    if not pdf_path.is_file() or pdf_path.stat().st_size>16*1024*1024:
        raise ValueError('请选择小于 16 MB 的印刷 PDF 文件。')
    raw=pdf_path.read_bytes()
    if not raw.startswith(b'%PDF-'):raise ValueError('未识别到 PDF 文件头。')
    original=PdfReader(io.BytesIO(raw),strict=False)
    if original.is_encrypted or len(original.pages)!=1:
        raise ValueError('请提供单页、未加密的印刷 PDF。')
    page=original.pages[0]
    if '/TrimBox' not in page or '/BleedBox' not in page:
        raise ValueError('文件未明确指定 TrimBox 或 BleedBox，不以默认值代替。')
    if int(page.get('/Rotate',0))!=0 or float(page.get('/UserUnit',1))!=1:
        raise ValueError('此阅读器只复验无旋转、默认比例的平面印稿。')
    with pdfium.PdfDocument(raw) as doc:
        q=doc[0]
        coordinates={name:tuple(callback()) for name,callback in
                     [('TrimBox',q.get_trimbox),('BleedBox',q.get_bleedbox),
                      ('MediaBox',q.get_mediabox),('CropBox',q.get_cropbox)]}
        for key,values in coordinates.items():
            if any(abs(float(a)-float(b))>.01 for a,b in zip(values,page['/'+key])):
                raise ValueError('两个解析器给出的实测框不一致，请人工复查。')
        if not all(v>0 for v in q.get_size()):raise ValueError('页面尺寸异常。')
        scale=2250/max(q.get_size())
        image=q.render(scale=scale,draw_annots=False).to_pil()
        cache=io.BytesIO()
        image.save(cache,format='PNG')
        q.close()
    mm=lambda values:[round(float(v)*25.4/72,4) for v in values]
    dims={k:mm((x1-x0,y1-y0)) for k,(x0,y0,x1,y1) in coordinates.items()}
    x0,y0,x1,y1=coordinates['TrimBox']
    xl,yb,xr,yt=coordinates['BleedBox']
    edges=mm((x0-xl,yt-y1,xr-x1,y0-yb))
    if min(edges)<-.001:raise ValueError('裁切超出出血框。')
    return dict(name=pdf_path.name,digest=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
        boxes_pt={k:[round(x,5) for x in v] for k,v in coordinates.items()},
        dims_mm=dims,bleed_ltrb_mm=edges,images=len(page.images),
        fonts=len(page['/Resources'].get('/Font',{}))),cache.getvalue()

def reader_html(report,bitmap):
    f=lambda dims:' × '.join(f'{x:.2f}' for x in dims)
    dim=report['dims_mm'];m=report['boxes_pt']['MediaBox']
    coords=report['boxes_pt']
    labels=''.join(f'<li><b>{letter}</b>{x:.2f}</li>'for letter,x in zip('左上右下',report['bleed_ltrb_mm']))
    rows=''.join(f'<tr><th>{k}</th><td>{"　".join(f"{x:.3f}" for x in vals)}</td></tr>' for k,vals in coords.items())
    image=base64.b64encode(bitmap).decode('ascii')
    return f'''<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>PDFium 单页验稿阅读器</title>
    <style>*{{box-sizing:border-box}}body{{font:15px/1.6 "Microsoft YaHei",sans-serif;color:#1c3534;background:#edf1ef;margin:0}}
    header{{background:#153933;color:#fffdf5;padding:17px 3%;display:flex;align-items:center;justify-content:space-between}}
    header strong{{font:700 21px "Noto Serif SC",serif}}header span{{font-size:14px;color:#d4e5da}}
    main{{display:grid;grid-template-columns:minmax(0,1fr) minmax(330px,29%);gap:21px;padding:24px 3%}}
    section,aside{{background:#fff;border:1px solid #d6dfd7;border-radius:12px;overflow:hidden}}
    section{{display:flex;flex-direction:column}}h2{{margin:0 0 12px;font-size:19px}}section h2{{font:600 15px/1.5 Consolas,"Microsoft YaHei",sans-serif;overflow-wrap:anywhere;padding:17px 20px;margin:0}}
    .stage{{background:#dbe2df;padding:4%;flex:1;display:grid;place-items:center}}
    img{{display:block;width:100%;max-height:calc(100vh - 275px);object-fit:contain;filter:drop-shadow(0px 4px 12px #18352525)}}
    .more{{padding:15px 21px}}.more p{{font-size:12px;color:#50675e;margin:5px 0;word-break:break-all}}
    aside{{padding:22px}}.flag{{background:#edf5ed;color:#17493b;font-size:13px;padding:6px 11px;display:inline-block;border-radius:6px}}
    .metric{{border-bottom:1px solid #dde5df;margin-top:15px;padding-bottom:12px}}
    .metric span{{font-size:14px;color:#576e64}}.metric strong{{display:block;font-size:clamp(20px,1.65vw,28px);line-height:1.65}}
    .metric i{{font-style:normal;font-size:14px}}ul{{display:flex;justify-content:space-between;padding:0;list-style:none;margin:9px 0}}
    li{{color:#23483d;font-size:16px}}li b{{color:#6f807b;font-weight:500;font-size:13px;display:block}}
    h3{{font-size:14px;margin:17px 0 5px}}table{{text-align:left;font:12px/1.85 Consolas,monospace;width:100%}}
    td{{word-break:break-all}}p{{color:#5e766c;font-size:13px;margin:10px 0 0}}
    @media(max-width:850px){{main{{grid-template-columns:1fr}}header{{flex-wrap:wrap}}}}@media print{{header{{color:#162d26}}img{{max-height:450px}}}}</style>
    <header><strong>PDFium　单页验稿阅读器</strong><span>本机文件　/　pypdf 交叉核对　/　1 页</span></header>
    <main><section><h2>{html.escape(report['name'])}</h2><div class="stage"><img alt="PDFium 直接渲染" src="data:image/png;base64,{image}"></div>
    <div class="more"><strong>{report['bytes']:,} 字节　·　{report['images']} 个位图　·　{report['fonts']} 项字体资源</strong>
    <p>SHA-256　{report['digest']}</p></div></section>
    <aside><h2>文件框值实测</h2><span class="flag">两个解析器坐标一致</span>
    <div class="metric"><span>裁切净尺寸　TrimBox</span><strong>{f(dim['TrimBox'])} <i>mm</i></strong></div>
    <div class="metric"><span>含出血画布　BleedBox</span><strong>{f(dim['BleedBox'])} <i>mm</i></strong></div>
    <div class="metric"><span>四边出血　mm</span><ul>{labels}</ul></div>
    <h3>PDF 原始坐标　pt</h3><table>{rows}</table>
    <p>按 72 pt = 25.4 mm 换算。只打开所选文件，不读取设计参数。框值仍需与实际厂商模板核对。</p></aside></main></html>'''

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('file',type=Path)
    parser.add_argument('--open',action='store_true')
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    inp=args.file.resolve()
    try:
        result,bitmap=measurement(inp)
    except Exception as err:
        raise SystemExit('无法验稿。'+(str(err) if isinstance(err,ValueError) else '请选取本工具导出的完整单页 PDF。'))
    directory=args.out or Path(__file__).resolve().parent/'runtime'/'验稿'
    directory.mkdir(parents=True,exist_ok=True)
    target=directory/(result['digest'][:14]+'.html')
    target.write_text(reader_html(result,bitmap),encoding='utf8')
    target.with_suffix('.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print('TrimBox mm',result['dims_mm']['TrimBox'],'BleedBox mm',result['dims_mm']['BleedBox'])
    print(target.resolve())
    if args.open:webbrowser.open(target.resolve().as_uri())
if __name__=='__main__':main()
