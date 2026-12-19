"""Offline subject selection. All art is authored locally, with no image fetches."""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
import re
import unicodedata
from vector import mix

# Longest matches own their characters. In particular 熊猫 is not also 猫,
# and 黄鹤楼 does not add an unrequested bird.
WORDS = {
    'house': ('巴公房子','巴公','bagong house','bagong'),
    'lane': ('黎黄陂路','黎黃陂路','黎黄陂','黎黄坡','lihuangpi road','lihuangpi'),
    'street': ('老汉口','汉口老街','街巷','街角','老街','老巷','老房子','老城','里份','巷子','街景','老建筑','市井','骑楼','吉庆街','江汉路','old street'),
    'tower': ('黄鹤楼','黃鶴樓','楼阁','古楼','古塔','宝塔','古亭','亭台','yellow crane tower','pagoda'),
    'bridge': ('长江大桥','长江二桥','长江桥','大桥','跨江桥','钢桥','铁桥','江桥','桥梁','桥','bridge'),
    'panda': ('大熊猫','熊猫','熊貓','国宝熊猫','panda'),
    'cat': ('猫咪','猫猫','小猫','猫','貓','喵','狸花','奶牛猫','虎斑','kitten','cat'),
    'dog': ('小狗','狗','犬','汪星人','柴柴','puppy','shiba','dog'),
    'porpoise': ('长江江豚','江豚','porpoise'),
    'koi': ('锦鲤','錦鯉','鲤鱼','金鱼','游鱼','红鱼','魚','小鱼','鱼跃','年年有余','双鱼','koi','carp'),
    'rabbit': ('玉兔','月兔','兔子','白兔','兔','bunny','rabbit'),
    'crane': ('丹顶鹤','白鹤','仙鹤','黄鹤','飞鹤','鹤','鶴','crane'),
    'noodle': ('武汉热干面','热干面','熱干面','热干麵','芝麻酱面','拌面','面条','面馆','拉面','吃面','面碗','过早','麵','noodles','noodle'),
    'cherry': ('樱花','櫻花','樱','樱树','赏樱','落樱','sakura','cherry blossom'),
    'plum': ('梅花','红梅','腊梅','蜡梅','寒梅','梅枝','plum blossom'),
    'lotus': ('荷花','莲花','荷叶','荷塘','荷池','荷莲','藕花','荷香','芙蕖','睡莲','莲蓬','夏荷','荷','lotus'),
    'bamboo': ('竹林','竹子','翠竹','修竹','竹叶','青竹','竹枝','竹','bamboo'),
    'plane': ('法国梧桐','梧桐','秋叶','法桐','梧桐叶','plane tree'),
    'osmanthus': ('桂花','金桂','桂树','木樨','丹桂','osmanthus'),
    'dumpling': ('粽子','粽','端午安康','端午','zongzi'),
    'boat': ('龙舟','划龙船','龙船','dragon boat'),
    'cake': ('月饼','月餅','mooncake'),
    'lantern': ('灯笼','花灯','灯会','元宵','新年','过年','春节','新春','除夕','年味','元旦','lantern'),
    'moon': ('中秋节','中秋','赏月','月亮','满月','圆月','月夜','明月','月色','月光','团圆','moon'),
    'coffee': ('咖啡','拿铁','摩卡','美式','coffee','latte'),
    'tea': ('茶叶','红茶','绿茶','喝茶','饮茶','茶馆','茶','tea'),
    'sail': ('帆船','渡轮','轮渡','帆影','归帆','小船','渡船','江帆','帆','sailboat','sail'),
    'rain': ('雨天','细雨','下雨','小雨','夜雨','雨','drizzle','rain'),
}
LABEL = {
    'house':'巴公房子','lane':'黎黄陂路','street':'老街铺面','tower':'飞檐楼阁','bridge':'跨江大桥',
    'panda':'熊猫','cat':'小猫','dog':'小狗','porpoise':'江豚','koi':'锦鲤','rabbit':'玉兔',
    'crane':'丹顶鹤','noodle':'热干面','cherry':'樱花','plum':'梅花','lotus':'荷花',
    'bamboo':'竹叶','plane':'梧桐叶','osmanthus':'桂花','dumpling':'粽子','boat':'龙舟',
    'cake':'月饼','lantern':'灯笼','moon':'圆月','coffee':'咖啡','tea':'茶盏','sail':'江帆','rain':'雨丝'
}
TITLES = {
    'house':'红砖旧影','lane':'街巷晴光','street':'铺子开门','tower':'飞檐入云','bridge':'一桥烟波',
    'cat':'猫儿探头','dog':'摇尾迎客','panda':'抱竹小憩','porpoise':'江豚逐浪','koi':'锦鳞听水',
    'crane':'白羽乘风','rabbit':'玉兔望月','noodle':'一碗过早','cherry':'枝头春信','plum':'一枝暗香',
    'lotus':'荷塘清夏','plane':'梧桐金雨','bamboo':'竹影摇风','osmanthus':'金桂满枝',
    'coffee':'杯里午后','tea':'新茶初沏','lantern':'灯火人家','boat':'竞渡江心','dumpling':'一叶端阳',
    'moon':'月满江城','cake':'饼里团圆','sail':'白帆归岸','rain':'雨落汉口'
}
NATURE={'cherry','plum','lotus','bamboo','plane','osmanthus'}
LIVING={'cat','dog','panda','porpoise','rabbit','koi','crane'}
LAND={'house','lane','street','tower','bridge'}
TABLE={'coffee','tea','noodle','dumpling','cake'}
SOFT={'tea','coffee','sail','rain','street','lane','house'}
HUES = {
    '#315C95':('蓝色','靛蓝','宝蓝','深蓝','海蓝','蔚蓝','蓝调','blue'),
    '#21715A':('绿色','墨绿','草绿','青绿','翡翠','松绿','竹绿','green'),
    '#147472':('青色','青花','湖绿','碧色','青瓷','湖蓝','青碧','teal'),
    '#BD392B':('红色','朱红','正红','大红','红金','中国红','red'),
    '#B04F72':('粉色','樱粉','粉红','粉紫','桃粉','粉彩','pink'),
    '#704785':('紫色','紫罗兰','薰衣草','香芋紫','purple'),
    '#BD6828':('橙色','橘色','橙红','orange'),
    '#A16A24':('金色','金黄','黄色','秋日','琥珀','gold'),
    '#282D37':('黑金','黑色系','黑白风','水墨','墨色'),
}
@dataclass(frozen=True)
class Brief:
    hero: str
    motifs: tuple[str,...]
    labels: tuple[str,...]
    text: str
    sky: str
    water: bool
    dark: bool
    hue: str
    def has(self,*keys):
        return any(k in self.motifs for k in keys)

def _contains(text, words):
    return any(t in text for t in words)

@lru_cache(240)
def parse(theme):
    s=unicodedata.normalize('NFKC',theme).lower().strip()
    s=re.sub(r'(?:不要|去掉|不含|不画|不用|没有|无)(?:的)?(?:'+'|'.join(re.escape(t) for keys in WORDS.values() for t in keys)+')','',s)
    # Resolve overlapping names before ranking. ASCII words require token boundaries.
    spans=[]
    for k,terms in WORDS.items():
        for term in terms:
            expr=(r'(?<![a-z])'+re.escape(term)+r'(?![a-z])') if term.isascii() else re.escape(term)
            for m in re.finditer(expr,s):spans.append((m.start(),m.end(),k))
    seen=[]
    occupied=set()
    for a,b,k in sorted(spans,key=lambda t:(t[0]-t[1],t[0])):
        if not occupied.intersection(range(a,b)):
            occupied.update(range(a,b))
            seen.append((a,k))
    order=list(dict.fromkeys(k for _,k in sorted(seen)))
    if not order and re.fullmatch(r'一?碗?面',s): order=['noodle']
    if s=='梧桐街':return None
    # Preserve the existing specialised plates on unmixed legacy topics.
    if not order:return None
    if 'house' in order or 'lane' in order:
        order=[k for k in order if k!='street']
        if not set(order)-{'house','lane','rain'}:return None
    if len(order)==1 and order[0] in SOFT-{'street'}:return None
    if 'rain' in order and not set(order)-{'sail','rain'}:return None
    if 'boat' in order and '端午' in s and '粽' not in s and 'dumpling' in order:
        order.remove('dumpling')
    explicit=set(order)
    if 'moon' in order and len(order)==1 and '中秋' in s:order.insert(0,'rabbit')
    if 'rabbit' in order and ('月兔' in s or '玉兔' in s) and 'moon' not in order:order.append('moon')
    if 'panda' in order and '竹' not in s and 'bamboo' not in order:order.append('bamboo')
    # A stated lead takes precedence over the default figure > food > landscape hierarchy.
    priorities={k:(0 if k in LIVING else 1 if k in TABLE or k=='boat' else 2 if k in {'house','lane','street','tower','bridge','sail'} else 3 if k in NATURE else 4 if k in {'lantern','moon'} else 5) for k in order}
    if 'boat' in order: priorities['boat']=.85
    if 'sail' in order:priorities['sail']=3.5
    if 'lantern' in order and 'street' in order:priorities['lantern']=1.8
    for pos,key in seen:
        qualifier=s[max(0,pos-6):pos]
        if key in priorities and re.search(r'(主角|主体|主图|聚焦|突出|特写|画一只|画一碗)(为|是|用|的|[:：])?$',qualifier):
            priorities[key]=-2
    lead=min(order,key=lambda k:priorities[k])
    order=[lead]+[k for k in order if k!=lead]
    # Five scene objects plus light and weather is the limit for one small print.
    order=order[:5]
    if _contains(s,('夜','星空','月色','月兔','中秋','团圆','night','midnight')) or 'moon' in order:
        sky='moon'
    elif _contains(s,('落日','晚霞','夕阳','日落','傍晚','黄昏','暮','橙光','sunset')):sky='sunset'
    elif _contains(s,('雪','冬日','snow')):sky='snow'
    elif 'rain' in order:sky='rain'
    elif _contains(s,('晨','日出','朝阳','清早','黎明','sunrise')):sky='dawn'
    else:sky='day'
    water=bool(set(order)&{'koi','porpoise','lotus','bridge','boat','sail','crane','tower'} or
               _contains(s,('长江','江滩','江面','江畔','江边','东湖','水面','湖边','湖畔','荷池','码头','轮渡','湖水','汉水','江水','river','lake')))
    hue=next((color for color,words in HUES.items() if _contains(s,words)),'')
    tags=[LABEL[k] for k in order if k in explicit]
    if 'moon' not in explicit and '月兔' in s:tags.append('圆月')
    names={'moon':'月夜','sunset':'晚霞','dawn':'晨光','rain':'细雨','snow':'落雪'}
    if sky!='day' and not (sky=='rain' and 'rain' in order) and not (sky=='moon' and 'moon' in order):tags.append(names[sky])
    if water and _contains(s,('长江','江滩','江面','江畔','江边','东湖','水面','湖边','湖畔','荷池','荷塘','码头','轮渡','湖水','汉水','江水','river','lake')):tags.append('水纹')
    return Brief(lead,tuple(order),tuple(tags),s,sky,water,sky=='moon',hue)

# Written facts only. Every visual element comes from an original vector routine.
REFS={
 'porpoise':[('武汉市政府 · 江豚的圆润体形和无背鳍特征','https://www.wuhan.gov.cn/sy/whyw/202604/t20260409_2750849.shtml')],
 'bridge':[('武汉市政府 · 武汉长江大桥主桥九孔，画面取钢桥意象','https://www.wuhan.gov.cn/sy/whyw/202611/t20261105_2875021.shtml')],
 'tower':[('武汉市政府 · 黄鹤楼五层飞檐和金色琉璃瓦','https://www.wuhan.gov.cn/zjwh/whrw/202608/t20260826_2838750.shtml')],
 'noodle':[('武汉市政府 · 过早文化和热干面配料','https://www.wuhan.gov.cn/ztzl/25zt/whgzwh/index.shtml')],
 'house':[
 ('武汉市政府 · 巴公房子的红砖与穹顶','https://www.wuhan.gov.cn/sy/whyw/202412/t20241206_2494358.shtml'),
 ('武汉市政府 · 红色穹顶与三角街角','https://www.wuhan.gov.cn/sy/whyw/202606/t20260612_2776504.shtml')],
 'lane':[
 ('武汉市商务局 · 黎黄陂路街区','https://sw.wuhan.gov.cn/xwdt/mtbd/202210/t20221004_2052136.shtml'),
 ('武汉市商务局 · 沿街空间与树影','https://sw.wuhan.gov.cn/xwdt/gzdt/202512/t20251209_2692087.shtml')]
}

def describe(cfg):
    b=parse(cfg.get('theme',''))
    if not b:return None
    lead=b.hero
    names=[TITLES[lead],LABEL[lead]+'花砖',LABEL[lead]+'折扇']
    if lead in {'cat','dog','rabbit','panda'}:
        if b.has('noodle'):names[0]='一起过早'
        elif b.has('coffee','tea'):names[0]='街角小坐'
        elif b.has('cake','moon'):names[0]='月下团圆'
        elif lead=='rabbit':names[0]='长耳来信'
    if lead=='coffee' and b.has('plane'):names[0]='梧桐午后'
    if lead=='koi' and b.has('lotus'):names[0]='荷间有鱼'
    if lead=='bridge' and b.has('cherry'):names[0]='江桥春晓'
    details='、'.join(b.labels)
    sources=[]
    for k in b.motifs:
        if k=='bridge' and ('长江大桥' not in b.text or '二桥' in b.text):continue
        if k=='tower' and not _contains(b.text,('黄鹤楼','黃鶴樓','yellow crane tower')):continue
        sources.extend(REFS.get(k,()))
    drawing='取'+details+'的意象绘制装饰插画。'
    if b.has('bridge','tower','house','lane','street'):drawing+='建筑为艺术概括。'
    return dict(key='local_'+'_'.join(b.motifs)+'_'+b.sky,names=names,
                descriptions=[
                   drawing,
                   '把'+LABEL[lead]+'和配景分成独立纹样，交错排进连续花砖。',
                   '将'+LABEL[lead]+'收进金边折扇，用深色底衬出扇骨与流苏。'],
                elements=list(b.labels),sources=sources)

def colors(base,b,cfg):
    """The manual ink wins over adjectives. Keep the page and footer inks intact."""
    c=dict(base)
    if b.hue and cfg.get('color')=='#B8442E':
        c['color']=b.hue
    a=c['color'];i=c['ink'];p=c['paper']
    c.update(cream=mix('#FFFFEF',p,.28),red=mix('#C94229',a,.16),
             coral=mix('#E9744D',a,.15),jade=mix('#227863',a,.10),
             sage=mix('#86AD76',a,.11),leaf=mix('#23584D',i,.27),
             amber=mix('#F6B94D',c['gold'],.18),ochre=mix('#AC5422',a,.18),
             pink=mix('#F3A0A8',a,.10),pale=mix(p,a,.15),
             sea=mix('#2A8B92',a,.10),deep=mix('#135266',i,.22),
             sky=mix('#97D3D0',a,.10),night=mix('#183651',i,.15),
             rust=mix(a,i,.35),milk=mix(p,'#FFFFFF',.76))
    if b.hue or cfg.get('color')!='#B8442E':
        c['sky']=mix(c['paper'],a,.44)
        c['sea']=mix(c['sea'],a,.45)
        c['pink']=mix(c['pink'],a,.28)
        c['amber']=mix(c['amber'],a,.21)
    if b.dark:
        c['sky']=mix('#294C69',a,.16)
        c['sea']=mix('#245773',a,.16)
    if b.sky=='sunset':
        c['sky']=mix('#F6A765',a,.17)
        c['sea']=mix('#AA6764',c['deep'],.25)
    if b.sky=='rain':
        c['sky']=mix('#7CA1AA',i,.12)
    if b.sky=='snow':
        c['sky']='#ADC5D0'
    return c
