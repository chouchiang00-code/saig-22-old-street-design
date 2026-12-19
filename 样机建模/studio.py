"""MOYI ATELIER  •  original product photography stages, procedural materials, no external models.
Run with bpy 4.5 and numerical postprocessor in the separate authoring environment.
Coordinates in decimetres. The printed face writes its real UV into a Cycles colour AOV.
"""
from __future__ import annotations
import os,math,sys,random,json,time
from pathlib import Path
from math import cos,sin,pi,sqrt,radians
import bpy
from mathutils import Vector, Euler, Matrix
from bpy_extras.object_utils import world_to_camera_view
BASE=Path(__file__).resolve().parent
OUT=Path(os.environ.get('MOYI_BLENDER_OUT',str(BASE/'renders')))
OUT.mkdir(exist_ok=True,parents=True)
rng=random.Random(86546)
def linear(c):
    return [((v+.055)/1.055)**2.4 if v>.04045 else v/12.92 for v in (int(c[i:i+2],16)/255 for i in (1,3,5))]+[1.]
def reset(res,samples):
    global scene
    rng.seed(6215)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.1
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.render.threads_mode='FIXED'
    scene.render.threads=max(2,min(12,int(os.environ.get('MOYI_THREADS',10))))
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.denoising_use_gpu=False
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.024 if samples>12 else .08
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=3
    scene.cycles.transmission_bounces=4
    scene.cycles.sample_clamp_indirect=3
    scene.render.resolution_x=res;scene.render.resolution_y=res
    scene.render.resolution_percentage=100
    scene.render.film_transparent=False
    scene.cycles.pixel_filter_type='BLACKMAN_HARRIS'
    scene.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
    scene.render.image_settings.color_depth='32'
    scene.render.image_settings.exr_codec='ZIP'
    scene.view_settings.view_transform='Standard'
    scene.world=bpy.data.worlds.new('Soft sky')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=linear('#EAF3FF')
    bg.inputs[1].default_value=.48
    v=scene.view_layers[0];v.name='Studio'
    a=v.aovs.add();a.name='InkUV';a.type='COLOR'
    v.use_pass_glossy_direct=True;v.use_pass_glossy_indirect=True;v.use_pass_glossy_color=True

def material(name,col,rough=.53,metal=0,noise=0,depth=.0007,grain=(1,1,1),tint=None,face=False,coat=0,sheen=0,flat=False):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=linear(col)
    n=m.node_tree.nodes;l=m.node_tree.links.new
    bs=n.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=linear(col)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Coat Weight'].default_value=coat
    bs.inputs['Coat Roughness'].default_value=.19
    bs.inputs['Sheen Weight'].default_value=sheen
    if flat:bs.inputs['Specular IOR Level'].default_value=.14
    tex=n.new('ShaderNodeTexCoord');tex.location=(-1120,0)
    if noise:
        mp=n.new('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.inputs[1].default_value=grain
        mp.location=(-890,20);l(tex.outputs['Object'],mp.inputs[0])
        nz=n.new('ShaderNodeTexNoise');nz.location=(-665,20)
        nz.inputs['Scale'].default_value=noise
        nz.inputs['Detail'].default_value=3.8
        nz.inputs['Roughness'].default_value=.69
        nz.inputs['Distortion'].default_value=.33
        l(mp.outputs[0],nz.inputs['Vector'])
        bp=n.new('ShaderNodeBump');bp.location=(-260,-250)
        bp.inputs['Strength'].default_value=.52
        bp.inputs['Distance'].default_value=depth
        l(nz.outputs['Fac'],bp.inputs['Height']);l(bp.outputs[0],bs.inputs['Normal'])
        if tint:
            ramp=n.new('ShaderNodeValToRGB');ramp.location=(-319,237)
            ramp.color_ramp.elements[0].position=.19
            ramp.color_ramp.elements[0].color=linear(tint)
            ramp.color_ramp.elements[1].position=.788
            ramp.color_ramp.elements[1].color=linear(col)
            l(nz.outputs[0],ramp.inputs[0]);l(ramp.outputs['Color'],bs.inputs['Base Color'])
    if face:
        uv=n.new('ShaderNodeUVMap');uv.location=(-1200,555)
        add=n.new('ShaderNodeVectorMath');add.operation='ADD';add.inputs[1].default_value=(0,0,1)
        add.location=(-970,515);l(uv.outputs['UV'],add.inputs[0])
        out=n.new('ShaderNodeOutputAOV');out.aov_name='InkUV';out.location=(-700,515)
        l(add.outputs[0],out.inputs[0])
    return m

def mesh(name,verts,faces,mat=None,uv=None,smooth=False):
    d=bpy.data.meshes.new(name+' geometry')
    d.from_pydata(verts,[],faces)
    d.update()
    if uv is not None:
        tex=d.uv_layers.new(name='Face')
        for p in d.polygons:
            for j in p.loop_indices:tex.data[j].uv=uv[d.loops[j].vertex_index]
    if smooth:
        for p in d.polygons:p.use_smooth=True
    ob=bpy.data.objects.new(name,d)
    scene.collection.objects.link(ob)
    if mat:d.materials.append(mat)
    return ob

def grid(name,fn,nx,ny,mat,face=False,uvfn=None):
    verts=[];uv=[];faces=[]
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx;v=j/ny;verts.append(fn(u,v))
            if face:uv.append((u,v) if uvfn is None else uvfn(u,v))
            if i<nx and j<ny:
                a=j*(nx+1)+i
                faces.append((a,a+1,a+nx+2,a+nx+1))
    return mesh(name,verts,faces,mat,uv if face else None,True)
def finish(o,bevel=0,thick=0,segments=4):
    if thick:
        s=o.modifiers.new('Material thickness','SOLIDIFY');s.thickness=thick;s.offset=-1
    if bevel:
        b=o.modifiers.new('Milled edges','BEVEL');b.width=bevel;b.segments=max(7,segments);b.harden_normals=True
        b.limit_method='ANGLE';b.angle_limit=.48
        b=o.modifiers.new('Face weighted normals','WEIGHTED_NORMAL');b.keep_sharp=True
    return o
def rot(o,angle):
    if angle:o.rotation_euler=(0,0,angle) if isinstance(angle,(float,int)) else angle
    return o
def box(name,co,dims,mat,bevel=0,angle=0):
    x,y,z=(a*.5 for a in dims)
    v=[(i*x,j*y,k*z) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]
    ob=mesh(name,v,faces,mat)
    ob.location=co
    return rot(finish(ob,bevel),angle)
def cyl(name,co,r,dep,mat,edge=0,angle=0,n=80):
    v=[(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for z in (-dep*.5,dep*.5) for i in range(n)]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    for i in range(n):faces.append((i,(i+1)%n,n+(i+1)%n,n+i))
    ob=mesh(name,v,faces,mat)
    for p in list(ob.data.polygons)[2:]:p.use_smooth=True
    ob.location=co
    return rot(finish(ob,edge),angle)
def spin(name,co,profile,mat,n=80):
    verts=[(r*cos(i*2*pi/n),r*sin(i*2*pi/n),z) for r,z in profile for i in range(n)]
    faces=[]
    for k in range(len(profile)-1):
        for i in range(n):
            j=k*n
            faces.append((j+i,j+(i+1)%n,j+(i+1)%n+n,j+i+n))
    ob=mesh(name,verts,faces,mat,smooth=True);ob.location=co
    return ob
def thread(name,lines,r,mat,detail=2):
    c=bpy.data.curves.new(name+' paths',type='CURVE');c.dimensions='3D';c.resolution_u=2
    c.bevel_depth=r;c.bevel_resolution=detail;c.use_fill_caps=True
    for pts in lines:
        s=c.splines.new('POLY');s.points.add(len(pts)-1)
        for v,p in zip(s.points,pts):v.co=(*p,1.)
    o=bpy.data.objects.new(name,c);scene.collection.objects.link(o);o.data.materials.append(mat)
    return o
def transform(center,theta):
    a=cos(theta);b=sin(theta);x,y,z=center
    return lambda i,j,k=0:(x+i*a-j*b,y+i*b+j*a,z+k)
def camera(co,aim,lens=62):
    d=bpy.data.cameras.new('Portrait lens')
    o=bpy.data.objects.new('Moyi studio camera',d);scene.collection.objects.link(o)
    o.location=co;o.rotation_euler=(Vector(aim)-Vector(co)).to_track_quat('-Z','Y').to_euler()
    if abs(co[0])>.2:
        back=(Vector(co)-Vector(aim)).normalized()
        right=Vector((0,1,0)).cross(back).normalized()
        up=back.cross(right).normalized()
        o.rotation_euler=Matrix([right,up,back]).transposed().to_euler()
    scene.camera=o;d.lens=lens;d.clip_start=.01;d.clip_end=135
    return o
def light(co,aim,power,size,col='#fff4e4',h=None):
    ld=bpy.data.lights.new('Diffused window',type='AREA')
    ld.energy=power;ld.shape='RECTANGLE';ld.size=size;ld.size_y=h or size
    ld.color=linear(col)[:3]
    o=bpy.data.objects.new('Softbox',ld);scene.collection.objects.link(o);o.location=co
    o.rotation_euler=(Vector(aim)-Vector(co)).to_track_quat('-Z','Y').to_euler()
    return o
def plant(tip,scale=.5,angle=1,shadow=False,flavor=0):
    # Eucalyptus sprig with ribbed, asymmetric and slightly curled laminae.
    t=transform(tip,angle)
    stem=material('Bark','#75654A',noise=150)
    leafm=[material('Sage'+str(j),c,rough=.49,noise=45,depth=.003,
            tint=['#214537','#3B5441','#435d30'][j]) for j,c in enumerate(['#6E865F','#819771','#A1A959'])]
    def point(f):return Vector(t(scale*(.19*sin(4*f)-.11*f),scale*(3*f-3),scale*(.22*sin(6*f)+.04*f)))
    thread('Stem',[[point(i/45) for i in range(46)]],.014*scale,stem)
    for i in range(8):
        f=1-i*.115
        for direction in (-1,1):
            a=(angle+direction*(.47+.71*rng.random())-.15)
            side=Vector((cos(a),sin(a),0))
            ax=Vector((-sin(a),cos(a),rng.uniform(-.24,.48)))
            root=point(f-.025*(direction+1))
            h=scale*(.54+.05*i+rng.random()*.22)
            w=h*(.18+.12*rng.random());z=Vector((0,0,1))
            twist=rng.uniform(-1.13,1.2)
            def fn(u,v):
                k=(2*u-1)*sin(pi*v)**.84
                return root+h*ax*v+side*(w*k+h*.08*sin(v*pi))+z*(k*w*twist+h*.18*sin(v*pi)-h*.11*abs(k))
            ob=grid('Eucalyptus',fn,8,14,rng.choice(leafm))
            vein=thread('Midrib',[[fn(.5,j/16)+z*(.003*scale) for j in range(14)]],.0033*scale,leafm[2])
            if shadow:ob.visible_camera=vein.visible_camera=False
def sky_shadow(span=1):
    # Secondary window frame outside the camera field, casting a soft stripe.
    shade=material('Window frame','#373942')
    for i in [-1,1]:
        o=box('Window shadow',((-1.38+1.01*i)*span,1.65*span,2.14*span),(.112*span,7*span,.03*span),shade,angle=-.42)
        o.visible_camera=False
    o=box('Transom',(-1.73*span,2.6*span,2.16*span),(7*span,.14*span,.03*span),shade,angle=-.42);o.visible_camera=False


def postcard(alt=False):
    # Letterpress stack on a writing desk. The plane lies on top of twenty 0.38 mm cotton sheets.
    desk=material('Oiled cherry','#BF895E',rough=.49,noise=7.9,depth=.0032,
         grain=(.48,9.8,2.),tint='#77422B')
    linen=material('Olive cloth spine','#52614F',noise=117,depth=.003,tint='#233934')
    paper=material('Paper cut edges','#FDF2DA',.76,noise=80,depth=.0008,tint='#DDD2BE')
    face=material('Uncoated cotton 350 gsm','#FCFBF7',.75,noise=210,depth=.0013,tint='#E6E3DD',face=True,flat=True)
    cream=material('Fibre envelope','#D2AA78',.71,noise=139,depth=.001,tint='#BA8759')
    metal=material('Brushed brass','#D2A05D',.29,.86,noise=150,depth=.00035)
    ebony=material('Dark resin','#203634',.25,coat=.7)
    box('Writing desk',(0,0,-.24),(9,8,.479),desk,.024,angle=radians(-11))
    # A linen bound journal, closed.
    rot1=radians(-13);book=transform((-.90,.946,.004),rot1)
    for z in [.014,.129]:
        box('Book cover',book(0,0,z),(1.47,1.79,.027),linen,.010,rot1)
    box('Book block',book(-.009,.002,.073),(1.435,1.735,.092),paper,.008,rot1)
    box('Book binding',book(-.720,0,.071),(.052,1.79,.143),linen,.012,rot1)
    for i in range(18):
        z=.03+i*.0047
        thread('Folio edges',[[book(.705,-.86,z),book(.705,.86,z)]],.00041,cream)
    # Envelope seam in the back left; a genuine folded triangular flap.
    ar=radians(-11 if not alt else 8)
    env=transform((-.096,.011,.15),ar)
    board=material('Cut edge of book board','#CD9E71',rough=.7,noise=197,depth=.001,tint='#8E613C')
    box('Kraft backing',env(0,.005,-.087),(1.624,1.174,.118),board,.011,ar)
    box('Kraft box lid',env(0,0,-.034),(1.674,1.205,.053),cream,.007,ar)
    box('Envelope',env(0,0,0),(1.67,1.20,.012),cream,.0041,ar)
    flap=mesh('Folded kraft paper',[env(-.83,.59,.007),env(-.046,-.13,.012),env(.046,-.13,.012),
               env(.83,.59,.007)],[(0,1,2,3)],cream)
    finish(flap,.0009,.002)
    # Fine pen and clip.
    rot2=radians(-36)
    pen=transform((.786,-.632,.044),rot2)
    for j,r,hh,m in [(0,.041,.95,ebony),(.416,.047,.49,ebony),(.671,.043,.028,metal),
            (.17,.048,.028,metal),(.138,.044,.009,metal),(-.48,.041,.024,metal),(-.514,.038,.046,ebony)]:
        cyl('Fountain pen',pen(0,j,.012),r,hh,m,.004,(pi/2,0,rot2))
    box('Spring clip',pen(.004,.482,.066),(.021,.33,.012),metal,.005,rot2)
    for y in [.34,.62]:box('Rivet',pen(.004,y,.057),(.02,.032,.02),metal,.006,rot2)
    # Porcelain cup at the edge of frame.
    cup=material('Stoneware','#FFF5DC',rough=.235,noise=102,depth=.0005,tint='#DBD2C4',coat=.35)
    coffee=material('Coffee','#3A1D0C',rough=.18,coat=.63)
    foam=material('Coffee crema','#AB713D',noise=47,depth=.00045,tint='#774023')
    cc=(1.035,.95,.002)
    spin('Cappuccino saucer',cc,[(.002,0),(.33,0),(.55,.019),(.625,.052),(.632,.057),(.63,.068),(.616,.073),(.543,.056),(.324,.036),(.001,.036)],cup)
    spin('Porcelain',cc,[(.001,.036),(.219,.036),(.238,.067),(.28,.11),(.328,.21),(.337,.323),(.337,.375),(.332,.382),(.316,.382),(.311,.37),(.31,.258),(.267,.12),(.001,.074)],cup)
    cyl('Espresso',(cc[0],cc[1],.313),.311,.018,coffee,.001)
    spin('Crema',cc,[(.29,.32),(.3,.322),(.311,.326)],foam)
    plant((-.32,1.28,.231),.383,-.88)
    angle=radians(11.2 if not alt else -8)
    center=(.003,.002,.161)
    for i in range(22):
        a=angle+.035*sin(i/9)+rng.uniform(-.003,.003)-.045
        ox=.024*cos(i/8)-.02;oy=.041*sin(i/13)-.021
        z=center[2]+i*.0039
        box('Cotton stock %02d'%i,(ox,oy,z),(1.48+(.0009 if i%4 else -.0024),1,.0038),paper,.00052,a)
    z=center[2]+.0039*22
    T=transform((center[0],center[1],z+.0021),angle)
    box('Card stock',(center[0],center[1],z),(1.48,1,.0039),paper,.00049,angle)
    grid('Printed surface 148 x 100',lambda u,v:T((u-.5)*1.48,(v-.5)),1,1,face,True)
    if alt:camera((-1.08,-2.37,2.61),(0,0,.23),67)
    else:camera((.153,-1.19,3.76),(.008,.012,.218),66)
    light((-2.35,2.45,3.7),(0,0,0),333,1.23,'#FFF2DB',1.43)
    light((1.71,-1.6,2.0),(0,0,0),39,2.1,'#DBEBFF')
    sky_shadow(.84)
    return [T((u-.5)*1.48,v-.5) for u,v in [(0,1),(1,1),(1,0),(0,0)]]

def main():
    key=sys.argv[1];res=int(sys.argv[2]);samples=int(sys.argv[3])
    target=OUT/(key+'_'+str(res))
    reset(res,samples)
    corners=globals()[key.split('-')[0]](key.endswith('-detail'))
    if corners:
        bpy.context.view_layer.update()
        coords=[]
        for point in corners:
            v=world_to_camera_view(scene,scene.camera,Vector(point))
            coords.append([v.x,1-v.y])
        target.with_suffix('.json').write_text(json.dumps(coords))
    scene.render.filepath=str(target.with_suffix('.exr'))
    if os.environ.get('SAVE_BLEND')=='1':
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(key+'.blend')),compress=True)
    t=time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print('DONE',key,res,samples,round(time.perf_counter()-t,2),flush=True)

def tote(alt=False):
    # Front and back of a 360 x 400 mm canvas tote. x is longitudinal weft; v rises from the bottom seam.
    wall=material('Warm limewash','#E4DAC4',rough=.9,noise=22,depth=.015,tint='#C0B29C')
    oak=material('Hook oak','#B37A43',rough=.37,noise=8,depth=.004,grain=(1,8,1),tint='#814827')
    canvas=material('Natural cotton canvas','#F1E6CC',rough=.83,noise=134,depth=.004,
         grain=(1.,1.48,1.15),tint='#BCAC8B',sheen=.13)
    shirt=material('Print mesh weft and warp','#F1E6CC',rough=.83,noise=134,depth=.004,
         grain=(1.,1.48,1.15),tint='#BCAC8B',face=True,sheen=.13)
    seams=material('Saddle thread','#E8DBC2',rough=.89,noise=195,depth=.001,tint='#B69E7D')
    folds=material('Canvas edge','#C6AD88',rough=.91,noise=130,depth=.003,tint='#B99D72')
    box('Plaster wall',(0,0,-.132),(35,35,.264),wall,.02)
    box('Hat rail',(0,2.68,.1),(18,.52,.19),oak,.035)
    brass=material('Burnished brass','#D7A66C',.44,.79)
    for x in [-2.45,0,2.45]:
        cyl('Screw cap',(x,2.68,.218),.179,.069,brass,.015)
        cyl('Peg',(x,2.68,.486),.095,.56,oak,.016)
        cyl('Toggle',(x,2.68,.787),.164,.126,oak,.046)
        cyl('Dowel',(x,2.68,.85),.054,.009,brass,.004)
    def surface(u,v,front=True):
        s=(u-.5)*2
        # Bag has a raised mouth at the straps and a soft sag between them.
        edge=abs(s);dv=1-v
        xx=s*(1.763-.07*v+.052*sin(pi*v*1.55)+.019*cos(7*v+s*1.8))
        xx+=.062*sin(v*4.33+.52)+.016*sin(v*14+s*2.1)+.014*sin(v*35+3*s)*edge**6
        xx+=.048*math.sin(v*2.75+s*.32)-.031
        yy=-2.997+3.921*v + .032*s-.032*cos(5*s-.22)+.028*cos(13*s)*dv**9
        yy+= v**4*(.074-.61*(abs(s)-.51)**2+.038*sin(11.5*s))
        yy+=.155*edge**8*dv**8+.080*s*dv**3-.04*dv**3*cos(s*6-.2)
        wf=(.36+.64*sin(u*pi)**.44)
        z=.324+.115*v+.03*sin(2.3*s-v*2.)
        if front:
            z+=wf*(.245+.044*cos(v*5.3)+.126*(1-s*s)*sin(pi*v))
        else:z-=.153*wf
        # Long radiating pulls at the attachment points and bias wrinkles by the side seam.
        bend=.35+.65*edge**1.6
        fall=sin(10*s+v*1.83+.36*sin(7*v))*cos(3*v-.2)
        warp=sin(20*s-v*4+2*sin(4.1*v+3.1*s))
        ripples=sin(56*s+13*v+2*sin(10*s+4*v))
        smooth=.077*fall+.042*warp+.013*ripples*edge**.9
        tension=0
        for sign in (-1,1):
            along=(s-sign*(.46+.19*dv))
            tension+=.092*sin(along*32+sign*6*dv+.5)*math.exp(-along*along*18)*v**3
            g=s-sign*(.47-.275*dv)
            tension+=.054*sin(28*g-.9)*math.exp(-g*g*20)*v**1.9
        z+= (smooth*bend+tension+.038*sin(36*v+6*s+.5*cos(17*s))*edge**5)*(.93 if front else .42)
        z+=.034*sin(40*v+5*s+2*sin(10*s+6*v))*dv**6+.028*sin(15*s+v*7)*dv**3
        z+=.018*sin(49*v+8*s+1.7*sin(17*v+s*2))*edge**3+.021*sin(19*s-11*v+2*sin(v*3))*sin(pi*v)
        z+=.045*sin(33*(v-.149*s+.08*cos(4*s)))*math.exp(-((v-.16*s-.118)/.092)**2)*(.1+edge)
        z-=.15*edge**12+.16*dv**13 if front else -.095*edge**12-.1*dv**13
        z+=.021*sin(94*v+s*3)*v**15
        return Vector((xx,yy,z))
    front=grid('Canvas front • 360 × 400 mm',surface,188,186,shirt,True)
    back=grid('Canvas lining',lambda u,v:surface(1-u,v,False),99,90,canvas)
    for side in [0,1]:
        def corner(u,v):
            a=surface(side,v);b=surface(side,v,False);p=a.lerp(b,u)
            p.x+=(2*side-1)*.037*sin(u*pi)
            return p
        grid('Gusset',corner,8,128,canvas)
    grid('Fold at base',lambda u,v:surface(u,.0).lerp(surface(u,.0,False),v),146,8,canvas)
    D=Vector((0,0,1))
    # Turned hem and double lockstitch along the upper fold.
    def hem(u,v):
        p=surface(u,.913+.087*v)
        return p+D*(.016+.013*sin(v*pi)+.006*cos(v*pi*2))
    finish(grid('Folded upper hem',hem,130,14,canvas),.002,.011)
    def stitch(name,f,n,r=.003):
        lines=[[f((i+.08)/n),f((i+.76)/n)] for i in range(n)]
        thread(name,lines,r,seams,1)
    for h in (.11,.885):
        stitch('Lockstitch',lambda u:hem(u,h)+D*.004,81,.004)
    for side in (.008,.992):
        thread('Side seam',[[surface(side,i/145)+D*.003 for i in range(146)]],.014,canvas)
        stitch('Thread tension',lambda v:surface(.021 if side<.5 else .979,.016+.89*v)+D*.006,99,.0041)
    stitch('Flat bottom stitch',lambda u:surface(.015+.97*u,.02)+D*.007,87,.0033)
    def strap(front=True):
        # Two tapering, sewn cotton straps passing over a peg.
        offset=.0 if front else -.059
        j0=surface(.262,.982,front);j1=surface(.738,.982,front)
        ztop=.646 if front else .434
        path=[]
        def cubic(a,b,c,d,n=64):
            for i in range(n):
                t=i/n;q=1-t;path.append(a*q**3+3*b*q*q*t+3*c*q*t*t+d*t**3)
        a=Vector((-.142+offset,2.674,ztop));b=Vector((.151+offset,2.674,ztop+.01))
        cubic(j0+D*(.053 if front else -.014),j0+Vector((.085,.46,.096)),a+Vector((-.145,-.432,.001)),a)
        for i in range(37):
            t=pi-pi*i/37;path.append(Vector((offset+.146*cos(t),2.674+.152*sin(t),ztop+.037*sin(2*t))))
        cubic(b,b+Vector((.105,-.294,.026)),j1+Vector((-.156,.76,-.07)),j1+D*(.05 if front else -.009))
        path.append(j1+D*(.05 if front else -.01))
        def band(u,v):
            j=round(v*(len(path)-1));p=path[j]
            step=(path[min(j+1,len(path)-1)]-path[max(0,j-1)]).normalized()
            normal=Vector((-step.y,step.x,0)).normalized()
            k=2*u-1
            twist=(.26+.74*math.exp(-((v-.48)/.125)**2))*1.14+.37*sin(14*v)
            return p+normal*(.131*k*cos(twist))+D*(k*.131*sin(twist)+.01*k*k)
        ob=grid('Handle / 26 mm',band,13,len(path)-1,canvas)
        finish(ob,.003,.025)
        for r in [.083,.917]:
            stitch('Handle saddle stitch',lambda v:band(r,v)+D*.0045,102,.0037)
        if front:
            for root in [.262,.738]:
                def tab(u,v):
                    return surface(root+.075*(u-.5),.913+.073*v)+D*(.048+.009*sin(u*pi))
                finish(grid('Handle reinforcement',tab,12,15,canvas),.004,.018)
                for xy in [lambda a:(a,a),lambda a:(a,1-a),lambda a:(a,.08),
                           lambda a:(a,.92),lambda a:(.08,a),lambda a:(.92,a)]:
                    stitch('Box cross stitch',lambda v:tab(*xy(.09+.82*v))+D*.0043,8,.0033)
    strap(False);strap(True)
    # The cropped foliage belongs to the foreground only.
    plant((-2.50,.8,1.32),1.36,-.32)
    plant((-3.25,.16,1.86),1.12,.47)
    walnut=material('Walnut plinth','#B27644',noise=7,depth=.006,grain=(.54,9,3),tint='#6E4021')
    box('Bench',(0,-3.464,.842),(11,.18,1.746),walnut,.045)
    clay=material('Terracotta','#AE664B',.88,noise=64,depth=.003,tint='#7B3A27')
    rot(spin('Flower pot',(-2.956,-3.38,1.15),[(.003,0),(.41,0),(.43,.02),(.59,.98),(.629,1.0),(.635,1.13),(.57,1.14),(.53,1.08),(.45,.56)],clay),(-pi/2,0,0))
    if alt:camera((-3.81,1.15,8.96),(-.076,-1.038,.56),72)
    else:camera((2.25,.8,12.97),(-.12,-.109,.45),69)
    light((-4.32,4.51,6.22),(0,0,0),879,2.56,'#FFF3E2',2.9)
    light((4.17,1.45,2.23),(0,0,0),113,3.29,'#F0F6FF',1.9)
    sky_shadow(1.64)
    return None

def magnet(alt=False):
    green=material('Mint enamel','#92B7B0',.26,metal=.21,noise=96,depth=.00011,tint='#81A59E',coat=.47)
    mint=material('Recessed gasket','#142D30',.61)
    chrome=material('Brushed chrome','#C4C7C7',rough=.206,metal=.86,noise=177,depth=.00016,grain=(1.2,.14,1.1))
    metal=material('Silver trim','#F0E6CF',rough=.16,metal=.72,coat=.43)
    glass=material('Rounded clearcoat edge','#F2EFE5',rough=.19,metal=.13,coat=.82)
    rubber=material('Magnetic backing','#262625',.56,noise=264,depth=.0004,tint='#111513')
    enamel=material('Printed enamel face','#F9FBF9',rough=.26,coat=.67,face=True)
    stock=material('Natural paper','#F9EACD',noise=113,depth=.00035,tint='#E8D9BD')
    ink=material('Ink – pencil','#557471',.86)
    terracotta=material('Ink – rose','#B45D41',.87)
    box('Liner',(0,0,-.266),(7,6,.23),mint)
    box('Upper compartment',(-.64,1.72,-.13),(2.42,2.44,.26),green,.053)
    box('Lower door',(-.64,-.806,-.13),(2.42,2.578,.26),green,.062)
    box('Side door',(1.62,-.04,-.13),(2.07,4.8,.26),green,.06)
    # Curved silver door handle; the bracket projects a separate occlusion shadow.
    for y in [.334,-.94]:
        cyl('Handle foot',(.466,y,.034),.064,.07,mint,.01)
        cyl('Handle boss',(.466,y,.082),.057,.126,chrome,.016)
    for co,m,w in [(.104,chrome,.042),(.138,metal,.029)]:
        thread('Cooler handle',[[ (.466+.018*sin(pi*t/58),.337-1.287*t/58,co+.081*sin(pi*t/58)) for t in range(59)]],w,m,7)
    # A corner of a shopping list is visible below the magnet. Fine lines and simple fruit drawings.
    slip=transform((-.205,-.558,.004),radians(-9.2))
    def note(x,y,h=0):
        return slip(x,y,h+.021*(max(0,-y+.045)*4)**3+.008*(x+.422)**6)
    finish(grid('Checklist',lambda u,v:note((u-.5)*.74,(v-.5)*.78),22,36,stock),.00019,.0013)
    thread('Ruled lines',[[note(-.292,.10-j*.092,.00056),note(.302,.10-j*.092,.00056)] for j in range(4)],.00092,ink)
    for i in range(3):
        x,y=-.266,.134-.092*i
        thread('Checkbox',[[note(x+u,y+v,.001) for u,v in [(0,0),(.032,0),(.032,.032),(0,.032),(0,0)]]],.0018,ink)
        if i<2:thread('Tick',[[note(x-.003,y+.018,.0019),note(x+.014,y+.002,.0019),note(x+.046,y+.042,.0019)]],.003,terracotta)
    for j in range(3):
        pts=[note(-.195+i*.013,.154-j*.092+.012*sin(1.6*i+j)*(.3+.7*cos(i))+.002*i,.00096) for i in range(10+5*j)]
        thread('Memo marks',[pts],.0027,ink)
    # The print area is a full square. The rounded protective acrylic edging is outside the cut line.
    angle=radians(-8.3 if alt else 7.5)
    m=transform((-.032,.045,.007),angle)
    box('Magnetic pad',m(0,0,.011),(.593,.593,.022),rubber,.006,angle)
    box('Side band',m(0,0,.036),(.610,.610,.032),glass,.006,angle)
    box('Face edge',m(0,0,.054),(.610,.610,.009),glass,.00445,angle)
    grid('Enamel tile • 60 × 60 mm',lambda u,v:m((u-.5)*.6,(v-.5)*.6,.0586),1,1,enamel,True)
    # A second fridge keepsake in the upper left gives scale, outside the print face.
    coral=material('Cherry red enamel','#BE492D',.21,coat=.73)
    pin=(-.538,.367,.007)
    cyl('Pin',pin,.094,.023,metal,.009)
    cyl('Ceramic pin',(-.538,.367,.031),.081,.038,coral,.017)
    if alt:camera((-.92,.25,1.532),(-.049,.026,.04),78)
    else:camera((-.88,-.31,1.95),(-.047,.032,.025),72)
    light((-.95,1.28,1.48),(-.18,.1,0),58,.67,'#FFF3DD',1.21)
    light((1.5,.446,1.09),(0,0,0),14,.22,'#E6F3FF',1.44)
    light((.1,-.94,1.52),(0,0,0),7,.52,'#F1F6FF')
    # A soft elongated specular band in the enamel, kept away from the centre.
    light((1.48,1.02,2.43),(0,0,0),7,.14,'#FDFBF4',1.12)
    return [m((u-.5)*.6,(v-.5)*.6,.0586) for u,v in [(0,1),(1,1),(1,0),(0,0)]]
