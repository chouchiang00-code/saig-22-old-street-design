"""Project schema, public motifs, size constraints and the reproducible print recipe."""
from __future__ import annotations
import copy
import hashlib
import json
import math
import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP
from vector import CMAP, mix, rgb

VERSION='2.0'
PRODUCTS={'postcard':'明信片','tote':'帆布袋印区','magnet':'方形冰箱贴'}
PALETTES=[
    ('朱砂','#B8442E'),('松石','#146C6B'),('靛青','#285485'),
    ('秋金','#B5701C'),('绛紫','#814358'),('青黛','#354D42')
]
THEMES={
 'bagong':('红砖转角','窗下的光','街角邮戳','BAGONG HOUSE','红砖穹顶与两翼立面，三层窗洞沿街展开。','门窗与曲栏反复穿插，织成带有光斑的折扇格。','截取弧形塔顶和拱门，压缩成一枚双色纪念章。'),
 'lane':('梧桐漫步','咖啡小巷','梧桐路签','LIHUANGPI ROAD','从石板路望过去，梧桐下的沿街店铺渐渐远去。','梧桐叶与街角咖啡杯交替排成一块桌布。','用梧桐叶和街灯记下散步时抬头的一瞬间。'),
 'river':('江面归帆','水波叠印','小船泊岸','RIVER LIGHT','远近帆影停在一片起伏的江面上。','弧线与三角帆依次翻转，织成连续水纹。','两面帆相聚成一枚小小的航行印记。'),
 'flower':('满庭初绽','四方花笺','一朵花信','IN BLOOM','花朵与枝叶以不同角度展开。','花瓣和花萼在方格之间相互咬合。','取一朵完整花冠，压入圆形章面。'),
 'tea':('茶香入画','一盏清风','茶桌小记','TEA LEAVES','一枝茶叶绕过冒着热气的杯盏。','叶脉和杯耳交错，留下卸下忙碌的一刻。','一杯茶和两片叶子，留作旅途的纪念。'),
 'rain':('雨夜街灯','点点窗雨','灯影听雨','AFTER RAIN','路灯在雨丝中投下金色的倒影。','雨滴和灯笼交织成明暗节奏。','一盏灯和一圈涟漪，构成雨夜小印。'),
 'cloud':('风里飞鸟','云纹手记','一朵远云','OPEN SKY','一对飞鸟掠过层叠的云头。','云朵和飞鸟穿过明暗交错的色块。','留一片云和飞鸟的轮廓作旅途记号。'),
 'tile':('几何花窗','巷里花砖','几何印记','STREET FORMS','将主题转成不同数量的花瓣、轮廓与线条。','层叠的装饰花砖随主题改变角度与排列。','缩减图形层次，保留一个清楚的几何中心。'),
}
DEFAULT={
 'theme':'巴公房子','title':'','color':'#B8442E','variant':0,'x':0,'y':0,'space':4,
 'ppi':300,'products':{
     'postcard':{'w':148,'h':100,'bleed':3,'safe':4},
     'tote':{'w':240,'h':280,'bleed':3,'safe':4},
     'magnet':{'w':60,'h':60,'bleed':3,'safe':4}},
 'credit':'local'
}

def motif(theme):
    t=theme.lower().replace(' ','')
    for k,words in [('bagong',('巴公','bagong')),
                    ('lane',('黎黄陂','黎黃陂','黎黄坡','lihuangpi','梧桐街')),
                    ('rain',('雨','灯','夜','rain','lamp')),
                    ('tea',('咖啡','茶','coffee','tea')),
                    ('flower',('花','梅','菊','樱','桂','兰','荷','菡萏','芙蓉','玉兰','莲','bloom','flower')),
                    ('river',('江','水','湖','帆','渡','河','船','海','码头','波','river','boat')),
                    ('cloud',('鸟','燕','鸥','云','风','空','cloud','bird'))]:
        if any(v in t for v in words):
            return k
    return 'tile'

def clean_text(raw,limit,title,allow_empty=False):
    if not isinstance(raw,str):
        raise ValueError(title+'需要输入文字。')
    txt=' '.join(unicodedata.normalize('NFC',raw).split())
    if not txt and allow_empty: return ''
    if not txt or not any(x.isalnum() for x in txt):
        raise ValueError(title+'至少含一个汉字、字母或数字。')
    if len(txt)>limit: raise ValueError(f'{title}最多 {limit} 个字。')
    if any(unicodedata.category(c)[0] in 'CM' or ord(c) not in CMAP for c in txt):
        bad=''.join(c for c in txt if ord(c) not in CMAP or unicodedata.category(c)[0] in 'CM')[:5]
        raise ValueError(f'{title}中「{bad}」暂不能排印，请换用常规汉字或英文。')
    return txt

def number(x,minimum,maximum,name,decimals=1):
    if type(x) not in (int,float) or not minimum<=x<=maximum or not math.isfinite(x):
        raise ValueError(f'{name}应在 {minimum} 到 {maximum} 之间。')
    if abs(round(x,decimals)-x)>1e-7:
        raise ValueError(f'{name}最多保留 {decimals} 位小数。')
    return round(x,decimals) if x!=int(x) else int(x)

def validate(project):
    if not isinstance(project,dict):
        raise ValueError('项目应为 JSON 对象。')
    cfg=copy.deepcopy(DEFAULT)
    if set(project)-set(cfg)-{'drawing'}:
        raise ValueError('含不支持的项目字段。请导入本工具导出的 project.json。')
    cfg['theme']=clean_text(project.get('theme',cfg['theme']),48,'主题')
    if project.get('drawing') is not None:
        from tracing import validate_drawing
        cfg['drawing']=validate_drawing(project['drawing'],cfg['theme'])
    cfg['title']=clean_text(project.get('title',''),64,'题签',True)
    if not isinstance(project.get('color',cfg['color']),str):
        raise ValueError('请重选主题色。')
    color=project.get('color',cfg['color']).upper()
    if not re.fullmatch(r'#[0-9A-F]{6}',color):
        raise ValueError('请使用六位十六进制色值。')
    cfg['color']=color
    for param,limits,name in [('x',(-100,100),'平移'),('y',(-100,100),'平移'),('variant',(0,9999),'纹样编号'),
                              ('space',(0,26),'留白'),('ppi',(150,600),'PPI')]:
        cfg[param]=int(number(project.get(param,cfg[param]),*limits,name,0))
    if project.get('credit') in ('local','text','image','both'):
        cfg['credit']=project['credit']
    specs=project.get('products',{})
    if not isinstance(specs,dict) or set(specs)-set(PRODUCTS):
        raise ValueError('请选择明信片、帆布袋或冰箱贴。')
    for key,vals in specs.items():
        if not isinstance(vals,dict) or set(vals)-set(cfg['products'][key]):
            raise ValueError('规格字段有误，请重设尺寸。')
        prod=cfg['products'][key]
        n=PRODUCTS[key]
        for param,limits,name in [('w',(40,500),'宽'),('h',(40,500),'高'),
                                  ('bleed',(.5,15),'出血'),('safe',(4,25),'安全边')]:
            prod[param]=number(vals.get(param,prod[param]),*limits,n+name+'（mm）')
        if max(prod['w'],prod['h'])/min(prod['w'],prod['h'])>2.65:
            raise ValueError(n+'长宽比过大，请控制在 2.65 以内。')
        if key=='magnet' and prod['w']!=prod['h']:
            raise ValueError('方形冰箱贴请使用相等的长宽。')
        if prod['safe']>min(prod['w'],prod['h'])*.15:
            raise ValueError(n+'安全边过大，须小于等于短边的 15%。')
    return cfg

def pixels(length,ppi):
    return int((Decimal(str(length))*ppi/Decimal('25.4')).quantize(Decimal('1'),rounding=ROUND_HALF_UP))

def stats(prod,ppi):
    w,h=prod['w'],prod['h']
    b=prod['bleed']
    W,H=round(w+2*b,2),round(h+2*b,2)
    return {'trim':[w,h],'bleed_box':[W,H],'margin':prod['safe'],'ppi':ppi,
            'pixels':[pixels(k,ppi) for k in (W,H)]}

def palette(cfg):
    # Keep the red-brick architectural material unchanged; adjust decorative inks.
    accent=cfg['color']
    ink='#193B3F'
    cream='#F9EFD7'
    if sum(rgb(accent))>2.2: accent=mix(accent,ink,.4)
    if sum(rgb(accent))<.58: accent=mix(accent,'#DF9A53',.32)
    n=cfg['variant']%6
    if accent!=PALETTES[0][1] or n:
        mod=mix(accent,PALETTES[n][1],.32 if n else 0)
        ink=mix('#152F34',mod,.34)
        cream=mix('#FFF6E2',mod,.09)
        gold=mix('#EEB24E',mod,.42)
        green=mix('#427D6A',mod,.47)
        blue=mix('#9ACDC8',mod,.48)
    else:
        gold,green,blue='#E7A645','#347469','#8DBFBE'
    return dict(ink=ink,paper=cream,color=accent,dark=mix(ink,accent,.32),
                light=mix(cream,accent,.22),gold=gold,green=green,
                brick='#C75033',shade='#89352A',blue=blue)

def seed(cfg):
    return int(hashlib.sha256((cfg['theme']+'#'+str(cfg['variant'])).encode()).hexdigest()[:12],16)

def job_id(cfg):
    return 'MY22-'+hashlib.sha256(json.dumps(cfg,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:10].upper()
