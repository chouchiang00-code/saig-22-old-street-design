"""Encode the EXR light field and the 16-bit UV coordinates for fast local printing."""
import json,sys,hashlib
from pathlib import Path
import OpenEXR,numpy as np
from PIL import Image,ImageFilter
def encode(src,folder,exposure=None):
    src=Path(src);key=src.stem.split('_')[0]
    kind=key.split('-')[0];folder=Path(folder)/key
    folder.mkdir(exist_ok=True,parents=True)
    f=OpenEXR.File(str(src))
    rgb=f.channels()['Studio.Combined'].pixels[:,:,:3].copy()
    uv=f.channels()['Studio.InkUV'].pixels[:,:,:3]
    mask=uv[:,:,2].clip(0,1)
    u=uv[:,:,0]/np.maximum(mask,.001)
    v=1-uv[:,:,1]/np.maximum(mask,.001)
    inds=mask>.003
    yr,xr=inds.nonzero();print('face',np.mean(inds),np.quantile(rgb[inds],[.05,.5,.95],axis=0))
    rect=int(xr.min()),int(yr.min()),int(xr.max()+1),int(yr.max()+1)
    if exposure is None:
        exposure={'postcard':.657,'tote':.82,'magnet':.84}[kind]
    def tone(c):
        # roll highlights smoothly to white, preserve contact shadows
        c=c.clip(0,100)*exposure
        c=np.where(c>.8,.8+.2*(1-np.exp(np.minimum(0,(.8-c)*5))),c)
        return np.uint8(np.rint(255*np.clip(np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055),0,1)))
    def gray(a,name,B=255):
        a=(a.clip(0,1)*B).round().astype('uint8' if B==255 else 'uint16')
        Image.fromarray(a).crop(rect).save(folder/(name+'.png'),compress_level=9)
    for z,k in [(u,'x'),(v,'y')]:
        gray(np.where(inds,z,0),k,65535)
    gray(mask,'alpha')
    shine=(f.channels()['Studio.GlossDir'].pixels+f.channels()['Studio.GlossInd'].pixels)*f.channels()['Studio.GlossCol'].pixels
    shine=(shine*exposure).mean(axis=2).clip(0,1)
    st=Image.fromarray(np.uint8(np.rint(255*shine**.5))).filter(ImageFilter.GaussianBlur(1.7)).crop(rect)
    st.save(folder/'gloss.png',compress_level=9)
    pic=Image.fromarray(tone(rgb))
    pic.save(folder/'stage.jpg',quality=97,subsampling=0,optimize=True)
    meta=dict(kind=kind,stage=key,resolution=pic.size,rect=rect,uv_precision=16,scale='1 Blender unit = 100 mm',
              camera='perspective',renderer='Blender 4.5.18 LTS / Cycles CPU',source='样机建模/studio.py',
              exr_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),exposure=exposure)
    if src.with_suffix('.json').is_file():meta['quad']=json.loads(src.with_suffix('.json').read_text())
    meta['sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in folder.iterdir() if p.suffix in ('.png','.jpg')}
    (folder/'map.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),'utf8')
    print(key,rect,folder)
if __name__=='__main__':encode(sys.argv[1],sys.argv[2],float(sys.argv[3]) if len(sys.argv)>3 else None)
