# Blenderの場面を組み立てる。MCPから exec(..., {'ROOT': ...}) で実行。ROOT/data を読み、ROOT/web/scene.glb を書き出す
import bpy,bmesh,json,math,struct,array,os
from mathutils import Vector
import numpy as np
N=json.load(open(ROOT+'/data/network.json',encoding='utf8'));L=N['lines']
LON0,LAT0=139.76,35.685;KX=math.cos(math.radians(LAT0))*111.32;KY=110.95;xy=lambda a,b:((a-LON0)*KX,(b-LAT0)*KY)
FPS=30;SECONDS=96;FRAMES=FPS*SECONDS;T0=3600        # 4:00から24時間
NAME='東京24時間'
if NAME in bpy.data.scenes:bpy.data.scenes.remove(bpy.data.scenes[NAME])
for c in [c for c in bpy.data.collections if c.name.startswith('T24_')]:
    for o in list(c.objects):bpy.data.objects.remove(o)
    bpy.data.collections.remove(c)
bpy.data.orphans_purge(do_recursive=True)
S=bpy.data.scenes.new(NAME);bpy.context.window.scene=S
def coll(n,parent=None):c=bpy.data.collections.new('T24_'+n);(parent or S.collection).children.link(c);return c
def lin(h):return tuple((lambda v:v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in (1,3,5))
def lift(h):                                         # 濃い紺などは暗い地図で見えないので明るくする
    import colorsys
    r=[int(h[i:i+2],16)/255 for i in (1,3,5)];a,b,c=colorsys.rgb_to_hls(*r);r=colorsys.hls_to_rgb(a,max(b,.56),c);return '#'+''.join('%02x'%round(v*255) for v in r)
def mat(n,col,emit=0,rough=.5,metal=0,alpha=1):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    b.inputs['Alpha'].default_value=alpha
    if emit:b.inputs['Emission Color'].default_value=(*col,1);b.inputs['Emission Strength'].default_value=emit
    if alpha<1:m.surface_render_method='BLENDED'
    return m
def obj(n,v,f,c,m=None,smooth=False):
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.validate();me.update();o=bpy.data.objects.new(n,me);c.objects.link(o)
    if m:me.materials.append(m)
    if smooth:me.shade_smooth()
    return o
# ── 地面 ──
G=coll('地形');cu=bpy.data.curves.new('陸地','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH'
for p in N['land']:
    s=cu.splines.new('POLY');n=len(p)//2;s.points.add(n-1);s.points.foreach_set('co',[v for i in range(n) for v in (p[2*i],p[2*i+1],0,1)]);s.use_cyclic_u=True
t=bpy.data.objects.new('tmp',cu);S.collection.objects.link(t);bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(t)
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.triangulate(bm,faces=bm.faces)
for f in bm.faces:
    if f.normal.z<0:f.normal_flip()
bm.to_mesh(me);me.name='陸地';land=bpy.data.objects.new('陸地',me);G.objects.link(land);me.materials.clear();me.materials.append(mat('陸地',lin('#2a3a50'),rough=.8,alpha=.55))
v=[];f=[]
for r in N['rivers']:
    P=[Vector((r['p'][i],r['p'][i+1])) for i in range(0,len(r['p']),2)];b=len(v)
    for i,p in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized()*r['w']/2;v+=[(p.x-d.y,p.y+d.x,.012),(p.x+d.y,p.y-d.x,.012)]
        if i:f.append((b+2*i-2,b+2*i-1,b+2*i+1,b+2*i))
obj('川',v,f,G,mat('川',lin('#16405f'),rough=.2,alpha=.8))
x=xy(139.7528,35.6852);g=[(x[0]+math.cos(a)*(.95+.12*math.sin(3*a)),x[1]+math.sin(a)*(1.05+.1*math.cos(2*a)),.016) for a in [i*math.tau/40 for i in range(40)]];obj('皇居',g,[tuple(range(40))],G,mat('緑地',lin('#2f6b4a'),rough=.9,alpha=.75))
# ── ランドマーク（高さ3.2倍・太さはさらに強調） ──
M=coll('ランドマーク');HS=3.2/1000
glass=mat('建物',lin('#8fa9c4'),emit=.12,rough=.25,metal=.3);white=mat('白い鉄骨',lin('#dfeaf5'),emit=.35,rough=.4);red=mat('赤い鉄骨',lin('#ff5a2a'),emit=.5,rough=.4);brick=mat('赤れんが',lin('#b5523b'),emit=.2);slate=mat('屋根',lin('#7f93ab'),emit=.18,rough=.6);lamp=mat('明かり',lin('#ffd98a'),emit=3)
class B:                                             # 部品を1つのメッシュに集める
    def __init__(s,name,at):s.v=[];s.f=[];s.m=[];s.mats=[];s.name=name;s.at=at
    def mi(s,m):
        if m not in s.mats:s.mats.append(m)
        return s.mats.index(m)
    def lathe(s,prof,m,n=16,c=(0,0),rot=0):
        b=len(s.v)
        for r,z in prof:s.v+=[(c[0]+r*math.cos(rot+k*math.tau/n),c[1]+r*math.sin(rot+k*math.tau/n),z) for k in range(n)]
        for i in range(len(prof)-1):
            for k in range(n):s.f.append((b+i*n+k,b+i*n+(k+1)%n,b+i*n+n+(k+1)%n,b+i*n+n+k));s.m.append(s.mi(m))
        s.f.append(tuple(b+(len(prof)-1)*n+k for k in range(n)));s.m.append(s.mi(m))
    def box(s,c,d,m,top=1):
        x,y,z=c;a,b,h=d[0]/2,d[1]/2,d[2];i=len(s.v)
        s.v+=[(x+sx*a*k,y+sy*b*k,z+zz) for zz,k in((0,1),(h,top)) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
        for q in((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):s.f.append(tuple(i+j for j in q));s.m.append(s.mi(m))
    def beam(s,a,b,w,m):
        a,b=Vector(a),Vector(b);d=(b-a).normalized();u=d.cross(Vector((0,0,1)) if abs(d.z)<.95 else Vector((1,0,0))).normalized()*w/2;t=d.cross(u.normalized())*w/2;i=len(s.v)
        s.v+=[tuple(p+q) for p in(a,b) for q in(u+t,t-u,-u-t,u-t)]
        for q in((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(3,2,1,0),(4,5,6,7)):s.f.append(tuple(i+j for j in q));s.m.append(s.mi(m))
    def done(s):
        o=obj(s.name,s.v,s.f,M);[o.data.materials.append(m) for m in s.mats];o.data.polygons.foreach_set('material_index',s.m);o.location=(*xy(*s.at),0);o.data.update();return o
def lattice(b,prof,m,w,n=4,rot=math.pi/4):
    R=[[(r*math.cos(rot+k*math.tau/n),r*math.sin(rot+k*math.tau/n),z) for k in range(n)] for r,z in prof]
    for i in range(len(R)-1):
        for k in range(n):
            q=(k+1)%n;b.beam(R[i][k],R[i+1][k],w,m);b.beam(R[i+1][k],R[i+1][q],w*.7,m);b.beam(R[i][k],R[i+1][q],w*.6,m);b.beam(R[i][q],R[i+1][k],w*.6,m)
h=lambda z:z*HS
b=B('東京スカイツリー',(139.8107,35.7101));lattice(b,[(.17*(1-z/640)+.045,h(z)) for z in range(0,351,50)],white,.014,6);b.lathe([(.035,0),(.035,h(497))],white,10)
b.lathe([(.07,h(335)),(.15,h(350)),(.15,h(372)),(.09,h(380))],glass,20);b.lathe([(.05,h(440)),(.105,h(447)),(.105,h(455)),(.05,h(462))],glass,20);b.lathe([(.151,h(359)),(.153,h(361)),(.151,h(363))],lamp,20);b.lathe([(.02,h(497)),(.014,h(634))],white,8);b.done()
b=B('東京タワー',(139.7454,35.6586));lattice(b,[(.2*math.exp(-z/95)+.018,h(z)) for z in(0,35,70,110,145,185,225,255)],red,.016);b.box((0,0,h(145)),(.12,.12,h(14)),white);b.box((0,0,h(223)),(.06,.06,h(9)),white);b.lathe([(.012,h(250)),(.006,h(333))],red,6);b.done()
b=B('都庁',(139.6917,35.6896));b.box((0,0,0),(.2,.42,h(150)),glass)
for y in(-.13,.13):b.box((0,y,h(150)),(.15,.13,h(80)),glass);b.box((0,y,h(230)),(.1,.09,h(13)),lamp)
b.done()
for nm,at,H,wd,k in(('サンシャイン60',(139.7193,35.7295),240,.2,1),('六本木ヒルズ',(139.7292,35.6604),238,.26,.92),('麻布台ヒルズ',(139.7404,35.6605),325,.21,.8),('渋谷スクランブルスクエア',(139.7023,35.6584),229,.2,.95)):
    b=B(nm,at);b.lathe([(wd*.6,0),(wd*.62,h(H*.55)),(wd*.6*k,h(H*.94)),(wd*.45*k,h(H))],glass,12 if '六本木' in nm or '麻布台' in nm else 4,rot=math.pi/4);b.lathe([(wd*.46*k,h(H)),(wd*.44*k,h(H+5))],lamp,8);b.done()
b=B('東京駅',(139.7661,35.6812));b.box((0,0,0),(.1,.62,.09),brick);b.box((0,0,.09),(.08,.6,.04),slate,.8)
for y in(-.24,.24):b.lathe([(.075,0),(.075,.13),(.07,.17),(.045,.22),(.012,.25)],slate,8,(0,y))
b.box((0,0,.09),(.11,.1,.06),brick);o=b.done();o.rotation_euler.z=-.35
b=B('レインボーブリッジ',(139.7637,35.6366))
for x in(-.3,.3):
    for y in(-.04,.04):b.box((x,y,0),(.03,.02,h(126)),white)
    b.box((x,0,h(118)),(.03,.09,h(6)),white)
b.box((0,0,h(50)),(1.15,.1,.02),white)
for y in(-.04,.04):
    P=[(x,h(56)+h(66)*(1-(1-abs(abs(x)-.0)/.3)) if abs(x)<=.3 and False else h(58)+h(64)*((x/.3)**2 if abs(x)<=.3 else max(0,1-(abs(x)-.3)/.27))) for x in [i*.0575 for i in range(-10,11)]]
    for (x0,z0),(x1,z1) in zip(P,P[1:]):b.beam((x0,y,z0),(x1,y,z1),.009,white)
o=b.done();o.rotation_euler.z=-.55
# ── 電車（長さ方向 = +y） ──
V=coll('車両');b=B('電車',(LON0,LAT0));bodym=mat('車体',(1,1,1),emit=1.2,rough=.35);win=mat('車窓',lin('#fff3cf'),emit=2.5);dark=mat('床下',lin('#1d2733'))
for i in range(3):
    y=(i-1)*.142;b.box((0,y,.012),(.082,.134,.03),bodym);b.box((0,y,.042),(.0835,.128,.02),win);b.box((0,y,.062),(.08,.134,.018),bodym,.86);b.box((0,y,0),(.05,.11,.012),dark)
tr=b.done();tr.location=(0,0,0);M.objects.unlink(tr);V.objects.link(tr)
# ── three.js へ ──
bpy.ops.object.select_all(action='DESELECT')
for c in(G,M,V):
    for o in c.objects:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=ROOT+'/web/scene.glb',export_format='GLB',use_selection=True,use_active_scene=True,export_apply=True,export_yup=True,export_animations=False)
bpy.ops.object.select_all(action='DESELECT');tr.hide_render=True;tr.hide_set(True)
sea=obj('海',[(-40,-40,-.02),(40,-40,-.02),(40,40,-.02),(-40,40,-.02)],[(0,1,2,3)],G,mat('海',lin('#0d2a45'),rough=.15,alpha=.5))
# ── 路線 ──
R=coll('路線');sub={}
OP={'TokyoMetro':'東京メトロ','Toei':'都営','JR-East':'JR東日本'}
def path(l):a=np.array(l['path'],dtype=np.float32).reshape(-1,3)/1000;return a
def poly(cu,a):s=cu.splines.new('POLY');s.points.add(len(a)-1);s.points.foreach_set('co',np.c_[a,np.ones(len(a),np.float32)].ravel());return s
ref=bpy.data.curves.new('線路の芯線','CURVE');ref.dimensions='3D'
for l in L:
    k=OP.get(l['op'],'私鉄・その他');sub.setdefault(k,None) or sub.__setitem__(k,coll(k,R));a=path(l);poly(ref,a)
    c=bpy.data.curves.new(l['name'],'CURVE');c.dimensions='3D';c.bevel_depth=.03;c.bevel_resolution=1;poly(c,a[::3] if (len(a)-1)%3==0 else np.r_[a[::3],a[-1:]]);c.materials.append(mat('線 '+l['name'],lin(lift(l['color'])),emit=.35));sub[k].objects.link(bpy.data.objects.new(l['name'],c))
refo=bpy.data.objects.new('線路の芯線',ref);V.objects.link(refo);refo.hide_render=True;refo.hide_set(True)
# ── 全列車：1区間=1点。時刻と位置を属性に持たせ、ジオメトリノードで動かす ──
raw=open(ROOT+'/data/trips.bin','rb').read();nt,np_=struct.unpack_from('<2I',raw);o=8;off=np.frombuffer(raw,'<u4',nt+1,o);o+=4*(nt+1);tt=np.frombuffer(raw,'<u2',np_,o).astype(np.float32)*2;o+=2*np_;ss=np.frombuffer(raw,'<u2',np_,o).astype(np.float32)/1000;o+=2*np_;ln=np.frombuffer(raw,'u1',nt,o)
last=np.zeros(np_,bool);last[off[1:]-1]=True;I=np.nonzero(~last)[0];own=np.repeat(ln,np.diff(off))[I]
keep=tt[I+1]>tt[I];I=I[keep];own=own[keep]
me=bpy.data.meshes.new('列車ダイヤ');me.vertices.add(len(I))
for n,a in(('t0',tt[I]),('t1',tt[I+1]),('s0',ss[I]),('s1',ss[I+1])):me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a)
me.attributes.new('line','INT','POINT').data.foreach_set('value',own.astype(np.int32))
C=np.array([(*lin(lift(l['color'])),1) for l in L],np.float32);me.attributes.new('col','FLOAT_COLOR','POINT').data.foreach_set('color',C[own].ravel())
to=bpy.data.objects.new('列車ダイヤ',me);V.objects.link(to)
tm=bpy.data.materials.new('電車の色');tm.use_nodes=True;nt_=tm.node_tree;b=next(x for x in nt_.nodes if x.type=='BSDF_PRINCIPLED');at=nt_.nodes.new('ShaderNodeAttribute');at.attribute_type='INSTANCER';at.attribute_name='col';nt_.links.new(at.outputs['Color'],b.inputs['Base Color']);nt_.links.new(at.outputs['Color'],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=2.2
tr2=tr.copy();tr2.data=tr.data.copy();tr2.name='電車（色つき）';V.objects.link(tr2);tr2.data.materials[tr2.data.materials.find('車体')]=tm;tr2.hide_render=True;tr2.hide_set(True)
g=bpy.data.node_groups.new('時刻表どおりに走らせる','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');g.is_modifier=True
def nd(t,**k):
    n=g.nodes.new(t)
    for a,b in k.items():setattr(n,a,b)
    return n
lk=lambda a,b:g.links.new(a,b)
def mth(op,a,b=None,c=None):
    n=nd('ShaderNodeMath',operation=op)
    for i,x in enumerate((a,b,c)):
        if x is None:continue
        if isinstance(x,(int,float)):n.inputs[i].default_value=x
        else:lk(x,n.inputs[i])
    return n.outputs[0]
def attr(n,t='FLOAT'):a=nd('GeometryNodeInputNamedAttribute',data_type=t);a.inputs['Name'].default_value=n;return next(s for s in a.outputs if s.enabled and s.name=='Attribute')
gi=nd('NodeGroupInput');go=nd('NodeGroupOutput');fr=nd('GeometryNodeInputSceneTime').outputs['Frame']
T=mth('MULTIPLY_ADD',mth('SUBTRACT',fr,1),86400/FRAMES,T0);t0,t1,s0,s1=map(attr,('t0','t1','s0','s1'))
sel=mth('MULTIPLY',mth('SUBTRACT',1,mth('GREATER_THAN',t0,T)),mth('GREATER_THAN',t1,T))
sp=nd('GeometryNodeSeparateGeometry',domain='POINT');lk(gi.outputs[0],sp.inputs[0]);lk(sel,sp.inputs['Selection'])
mr=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');u=mth('DIVIDE',mth('SUBTRACT',T,t0),mth('SUBTRACT',t1,t0));lk(u,mr.inputs[0]);e=mth('ADD',mth('MULTIPLY',mr.outputs[0],.45),mth('MULTIPLY',u,.55));s=mth('MULTIPLY_ADD',mth('SUBTRACT',s1,s0),e,s0)
oi=nd('GeometryNodeObjectInfo',transform_space='ORIGINAL');oi.inputs['Object'].default_value=refo
sc=nd('GeometryNodeSampleCurve',mode='LENGTH',data_type='FLOAT_VECTOR');lk(oi.outputs['Geometry'],sc.inputs['Curves']);lk(s,sc.inputs['Length']);lk(attr('line','INT'),sc.inputs['Curve Index'])
setp=nd('GeometryNodeSetPosition');lk(sp.outputs[0],setp.inputs['Geometry']);cr=nd('ShaderNodeVectorMath',operation='CROSS_PRODUCT');lk(sc.outputs['Tangent'],cr.inputs[0]);cr.inputs[1].default_value=(0,0,1)
sg=mth('MULTIPLY',mth('SIGN',mth('SUBTRACT',s1,s0)),-.045);sl=nd('ShaderNodeVectorMath',operation='SCALE');lk(cr.outputs[0],sl.inputs[0]);lk(sg,sl.inputs['Scale']);ad=nd('ShaderNodeVectorMath',operation='ADD');lk(sl.outputs[0],ad.inputs[0]);lk(sc.outputs['Position'],ad.inputs[1]);a2=nd('ShaderNodeVectorMath',operation='ADD');lk(ad.outputs[0],a2.inputs[0]);a2.inputs[1].default_value=(0,0,.03);lk(a2.outputs[0],setp.inputs['Position'])
al=nd('FunctionNodeAlignRotationToVector',axis='Y');lk(sc.outputs['Tangent'],al.inputs['Vector'])
ti=nd('GeometryNodeObjectInfo',transform_space='ORIGINAL');ti.inputs['Object'].default_value=tr2;ti.inputs['As Instance'].default_value=True
io=nd('GeometryNodeInstanceOnPoints');lk(setp.outputs[0],io.inputs['Points']);lk(ti.outputs['Geometry'],io.inputs['Instance']);lk(al.outputs[0],io.inputs['Rotation']);io.inputs['Scale'].default_value=(1.5,1.2,1.5);lk(io.outputs[0],go.inputs[0])
to.modifiers.new('時刻表どおりに走らせる','NODES').node_group=g
# ── 時間・カメラ・光 ──
S.frame_start=1;S.frame_end=FRAMES;S.render.fps=FPS;S.render.resolution_x=1920;S.render.resolution_y=1080
for k in range(24):S.timeline_markers.new('%02d:00'%((4+k)%24),frame=1+round(k*FRAMES/24))
cam=bpy.data.objects.new('カメラ',bpy.data.cameras.new('カメラ'));S.collection.objects.link(cam);S.camera=cam;cam.data.lens=35;cam.data.clip_end=300;cam.data.clip_start=.05
tg=bpy.data.objects.new('カメラの注視点',None);S.collection.objects.link(tg);k=cam.constraints.new('TRACK_TO');k.target=tg;k.track_axis='TRACK_NEGATIVE_Z';k.up_axis='UP_Y'
for fr_,p,q in((1,(0,-30,30),(0,0,0)),(720,(-10,-15,10),(-1,1,0)),(1440,(9,-9,4),(0,0,-.6)),(2160,(8,14,12),(0,0,0)),(FRAMES,(0,-24,34),(0,0,0))):
    cam.location=p;cam.keyframe_insert('location',frame=fr_);tg.location=q;tg.keyframe_insert('location',frame=fr_)
sun=bpy.data.objects.new('太陽',bpy.data.lights.new('太陽','SUN'));S.collection.objects.link(sun);sun.rotation_euler=(.7,.3,.5)
w=bpy.data.worlds.new('空');S.world=w;w.use_nodes=True;bg=next(x for x in w.node_tree.nodes if x.type=='BACKGROUND')
night,day=(.004,.008,.022,1),(.05,.1,.17,1)
for hr,d in((4,0),(5,.15),(7,1),(16,1),(18.5,.15),(19.5,0),(28,0)):
    fr_=1+(hr-4)/24*FRAMES;sun.data.energy=.25+2.2*d;sun.data.keyframe_insert('energy',frame=fr_);bg.inputs[0].default_value=[a*(1-d)+b_*d for a,b_ in zip(night,day)];bg.inputs[0].keyframe_insert('default_value',frame=fr_)
S.render.engine='BLENDER_EEVEE';S.view_settings.view_transform='AgX';S.frame_set(720)
STATS=dict(segments=len(I),lines=len(L),glb=os.path.getsize(ROOT+'/web/scene.glb'),objects=len(S.objects))
