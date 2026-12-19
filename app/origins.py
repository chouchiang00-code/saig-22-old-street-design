"""Per-component attribution; information imported from a project is never described as a verified API call."""
from pathlib import Path
from functools import lru_cache
import hashlib,json,io,zipfile
from vector import FONT_PATH,ICC_BYTES
from params import PRODUCTS,seed,job_id
from designs import describe,required_panels
from materials import stage_data,material_note
from press_ai import source_dir,sha
from tracing import panels,plain
APP=Path(__file__).resolve().parent
LIB=APP/'library'
PROOF_FILE='等比校样/标尺与裁切对位.pdf'
GRAPHICS='依据/创作与样机记录.json'
def references(cfg,refs):
    desc=describe(cfg)
    if desc['source']=='mix':
        return desc.get('sources',[])
    return refs.get(desc['key'],[])
@lru_cache(1)
def font_digest():return sha(FONT_PATH.read_bytes())
@lru_cache(32)
def _verified(path,mtime,size,expected):
    return sha(Path(path).read_bytes())==expected
def original_info(cfg):
    if not cfg.get('drawing'):return None,None
    receipt=cfg['drawing']['receipt'];stem=receipt['raw_sha256']
    for path in (source_dir(),LIB/'原始凭据',source_dir().parent/'交接原件'):
        photo=path/(stem+'.'+receipt['ext'])
        meta=path/(stem+'.json')
        if not photo.is_file() or not meta.is_file():continue
        try:
            stat=photo.stat()
            if json.loads(meta.read_text('utf8'))==receipt and _verified(str(photo),stat.st_mtime_ns,stat.st_size,stem):
                return photo,('外部导入原件摘要一致，生成声明待核实' if path.name=='交接原件' else '随包原件摘要一致' if path==LIB/'原始凭据' else '本机原件摘要一致')
        except (OSError,ValueError):pass
    return None,'仅导入路径和声明，原始文件未在本机核实'
def style_title(cfg,s):
    return describe(cfg)['names']['ABC'.index(s)]
def individual(cfg,s,k,refs,mark,credit,master):
    desc=describe(cfg)
    ix='ABC'.index(s);key=f'{job_id(cfg)}-{s}-{k}'
    label=PRODUCTS[k];title=desc['names'][ix];product=cfg['products'][k]
    mat=material_note(k,product['w'],product['h'])
    sample='产品试样/'+key+'.jpg'
    actual='印刷PDF/'+key+'.pdf'
    allfiles=' | '.join((actual,master,sample,PROOF_FILE))
    local_right='自编绘图程序，AI 辅助制作。使用前请核对题签、历史外观和商业权利。'
    by='墨以江岸 / Codex 辅助设计'
    rows=[]
    def add(id,element,creator,where,right,change,marks=mark,files=allfiles):
        rows.append([key,label,title,id,element,creator,where,right,change,marks,files])
    add('L01','满版底色、辅助图形与版心',by,'app/art.py / artwork，app/params.py / palette',
        local_right,f'主题「{cfg["theme"]}」，装饰色 {cfg["color"]}，变化 {cfg["variant"]}。{credit}。')
    graphic={'ink':'app/art.py、architecture.py、patterns.py','type':'app/designs.py / monogram',
            'mix':'app/localart.py、local_*.py 及 '+GRAPHICS,'ai':'app/designs.py / custom、app/tracing.py'}[desc['source']]
    add('L02–05',('图形与配景','纹样组合','纪念章')[ix],by,graphic,local_right,
        desc['descriptions'][ix]+f' 构图种子 {seed(cfg)}。')
    if desc['source']=='mix':
        for i,term in enumerate(desc['elements']):
            add(f'ART{i+1:02d}',term+' · 主题意象',by,'app/local_brief.py 识别，app/local_*.py 绘制',
                local_right,'按主题拆分意象，版式会提炼或省略配景，细节请对照分层母版。')
    if desc['source']=='ai':
        d=cfg['drawing'];r=d['receipt'];orig,status=original_info(cfg)
        proof='依据/AI生成原始凭据.zip' if orig else 'project.json'
        add('AIGC','生成原件与提示词',r['model']+' / 赛方服务',f'{r["generated"]}，SHA-256 {r["raw_sha256"]}',
            'AI 生成。原始提示与使用记录随稿保存，未作商用权属认证。',f'{status}。{d["method"]}，原始尺寸 {r["pixels"][0]} × {r["pixels"][1]} px，{r["duration_ms"]} ms。',mark,proof+' | '+GRAPHICS)
        pages=panels(d)
        for j in required_panels(cfg,s):
            add(f'VEC{j+1}',('主景','单独图标','辅助花纹','主题图记')[j]+' · 图块 '+str(j+1),
                r['model']+' / VTracer 0.6.15','project.json / drawing，原图裁取区 '+str(d['crops'][j]),
                '本次生成内容的轮廓转换。工具许可及版本见依据记录。请检查题材、文字与外观。',
                f'有限色分层，保留 {len(pages[j][0])} 条路径。细节经过简化，题签另行转曲。')
    for ii,(label_source,url) in enumerate(references(cfg,refs)):
        add('REF'+str(ii+1),'公开事实与外观核对',str(label_source),str(url),'只核对公开资料，不使用网页配图。','艺术表现，未作建筑测绘复原。')
    add('L06','题签与地名','店员输入 / 代码排版','project.json / theme、title；app/vector.py',
        '自拟示例或店员提供文字，请确认使用范围及权利。',(cfg['title'] or cfg['theme'])+'。'+credit)
    add('TYPE','题签、字号与标识用字','Noto Serif SC / Adobe','app/fonts/NotoSerifSC-VF.ttf，SHA-256 '+font_digest(),
        '按 SIL OFL 1.1 分发排字工具。授权文本见 依据/OFL.txt。','以 fontTools 提取实际字形，印刷文件全部转为轮廓。')
    add('L08–09','显式 AI 提示及波纹署名',by,'app/art.py / _footer',local_right,'独立矢量层，固定在裁切线和安全边内。')
    add('PROFILE','色彩描述','LittleCMS / Pillow','依据/sRGB.icc，SHA-256 '+sha(ICC_BYTES),
        '在本机通过 LittleCMS 生成的 sRGB 配置。','写入 PDF 的 DefaultRGB，未代入特定印厂 CMYK 曲线。','与印刷稿相同',actual+' | 依据/sRGB.icc')
    add('MOCK','样机、环境、道具与材质',by,'app/stages/'+k+'/map.json，样机建模/studio.py，app/materials.py',
        'Blender 程序建模，所有场景物件和材料均自建，无外部模型、图库和纹理。仅作展示。',
        mat+' Cycles 光影与 UV 坐标套入本件 PDF 净裁区。','预览图右下，实物图案内另有标识。',sample+' | '+GRAPHICS)
    return rows
def evidence(cfg,files,styles):
    d=cfg.get('drawing');subject=describe(cfg)
    data={'作品号':job_id(cfg),'主题':cfg['theme'],'识别与构图':subject,'按套索引':{},
          '排字':{'字体':'Noto Serif SC','字库SHA256':font_digest(),'许可':'SIL OFL 1.1',
               '说明':'https://openfontlicense.org/ofl-faq/'},
          '印刷色彩':{'空间':'sRGB / DefaultRGB ICCBased','配置摘要':sha(ICC_BYTES),'输出注意':'保留嵌入配置，厂商确认后再转设备色。'},
          '样机':{},'审核':'请在下单前核对权属、题材与工艺。本表陈述来源和处理记录，不构成版权认证。'}
    files['依据/OFL.txt']=(APP/'fonts'/'OFL.txt').read_bytes()
    files['依据/sRGB.icc']=ICC_BYTES
    if d:
        raw,status=original_info(cfg)
        data['图像生成']={k:v for k,v in d.items() if k!='paths'}
        data['图像生成']['核对']=status
        data['图像生成']['矢量工具']='https://github.com/visioncortex/vtracer'
        data['图像生成']['图块路径数']=[len(a) for a,b in panels(d)]
        files['依据/VTracer-LICENSE.txt']=(APP/'VTracer-LICENSE.txt').read_bytes()
        if raw:
            evidence_bytes=io.BytesIO()
            with zipfile.ZipFile(evidence_bytes,'w',compression=zipfile.ZIP_STORED) as a:
                a.writestr('AI生成原件_只作核对'+raw.suffix,raw.read_bytes())
                a.writestr('原件记录.json',json.dumps(d['receipt'],ensure_ascii=False,indent=2).encode())
                a.writestr('请保留原件.txt','原件保持下载时的文件字节，供内部比对。勿将原件用作印刷或对外发布。请使用有显式标识的成稿。'.encode('utf-8-sig'))
            files['依据/AI生成原始凭据.zip']=evidence_bytes.getvalue()
    for p in PRODUCTS:
        stage=APP/'stages'/p/'map.json'
        data['样机'][p]=dict(stage_data(p),stage_manifest='app/stages/'+p+'/map.json',stage_manifest_sha256=sha(stage.read_bytes()),material=material_note(p,cfg['products'][p]['w'],cfg['products'][p]['h']))
    for s in styles:
        data['按套索引'][s]={'方案':style_title(cfg,s),'图块':[j+1 for j in required_panels(cfg,s)]}
    files[GRAPHICS]=json.dumps(data,ensure_ascii=False,indent=2).encode()

