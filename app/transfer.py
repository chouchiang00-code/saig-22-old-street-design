"""Read a studio print ZIP without extracting archives. Only data with the supported schema is imported."""
import io, json, os, tempfile, zipfile
from pathlib import Path
from PIL import Image
from params import validate
from press_ai import source_dir,sha

MAX_ZIP=96*1024*1024
RECEIPT='依据/AI生成原始凭据.zip'

def _read(z,name,limit):
    matches=[e for e in z.infolist() if e.filename==name]
    if len(matches)!=1:raise ValueError('缺少或重复文件 '+name)
    info=matches[0]
    if (info.flag_bits&1 or info.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
        or not 0<info.file_size<=limit):raise ValueError('压缩包中的必要文件不符合要求。')
    with z.open(info) as f:
        value=f.read(limit+1)
    if len(value)!=info.file_size:raise ValueError('文件长度不符。')
    return value

def _put(what,where):
    where.parent.mkdir(parents=True,exist_ok=True)
    name=None
    try:
        with tempfile.NamedTemporaryFile(dir=where.parent,delete=False) as tmp:
            name=Path(tmp.name)
            tmp.write(what)
        os.replace(name,where)
    finally:
        if name:name.unlink(missing_ok=True)

def read_delivery(data):
    if not 0<len(data)<=MAX_ZIP:raise ValueError('交付压缩包超过 96 MB。')
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if len(z.infolist())>190:raise ValueError('请选择直接从设计台导出的九稿 ZIP。')
            manifest=_read(z,'SHA256SUMS.txt',65536).decode('utf-8-sig').splitlines()
            def verified(name,limit):
                raw=_read(z,name,limit)
                if manifest.count(sha(raw)+'  '+name)!=1:raise ValueError('包内文件摘要不符，请重新导出。')
                return raw
            cfg=validate(json.loads(verified('project.json',2050000)))
            if not cfg.get('drawing'):return cfg
            if RECEIPT not in z.namelist():
                if any(line.endswith('  '+RECEIPT) for line in manifest):raise ValueError('原件凭据缺失。')
                return cfg
            evidence=verified(RECEIPT,25*1024*1024)
        row=cfg['drawing']['receipt']
        with zipfile.ZipFile(io.BytesIO(evidence)) as z:
            if len(z.infolist())>10:raise ValueError('原始凭据格式异常。')
            if json.loads(_read(z,'原件记录.json',16400))!=row:raise ValueError('凭据与图稿记录不匹配。')
            raw=_read(z,'AI生成原件_只作核对.'+row['ext'],24*1024*1024)
        if sha(raw)!=row['raw_sha256']:raise ValueError('原始图像摘要与作品记录不吻合。')
        with Image.open(io.BytesIO(raw),formats=('PNG','JPEG','WEBP')) as im:
            if (list(im.size)!=row['pixels'] or im.width*im.height>24_000_000 or
                im.format!={'jpg':'JPEG','png':'PNG','webp':'WEBP'}[row['ext']]):raise ValueError('原图格式或尺寸不符。')
            im.verify()
        # Imported original and external declaration are kept apart from on-device model receipts.
        dest=source_dir().parent/'交接原件'/row['raw_sha256']
        _put(raw,dest.with_suffix('.'+row['ext']))
        _put(json.dumps(row,ensure_ascii=False,indent=2).encode(),dest.with_suffix('.json'))
        return cfg
    except (OSError,zipfile.BadZipFile,NotImplementedError,KeyError,TypeError,RecursionError,Image.DecompressionBombError) as exc:
        raise ValueError('未能读入完整的九稿 ZIP，请核对导出文件。') from None
