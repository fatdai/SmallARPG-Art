"""Original stylized modular map-kit 01. Run with Blender 4.3+ in background.
All geometry is authored in metres, Blender Z-up. Map coordinates use
Blender(x,-z,y) = Unity logical (x,y,z). Root anchor is first cell center, ground z=0.
Source scenes, meshes, UVs, materials, references, FBX and validation manifest.
"""
from pathlib import Path
import bpy, bmesh, math, random, json, hashlib, sys
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'Preview'; OUT=ROOT/'Export'/'FBX'; MAN=ROOT/'Manifest'
for p in [P,OUT,MAN]: p.mkdir(parents=True,exist_ok=True)
random.seed(34)
bpy.ops.wm.read_factory_settings(use_empty=True)
# The initial scene becomes assembly; assets have independent editable scenes.
assembly=bpy.context.scene
assembly.name='Assembly_Grid_11x7'
PALETTE={'stone_a':0,'stone_b':1,'stone_c':2,'cap':3,'mortar':4,'moss_stone':5,'wood':6,'wood_light':7,'iron':8,'brass':9,'bark':10,'bark_lite':11,'pine_dark':12,'pine_mid':13,'pine_lite':14,'teal':15}
def mat(name, path, rough=.82, metallic=0.):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(.48,.4,.29,1)
    nodes=m.node_tree.nodes;pr=nodes.get('Principled BSDF')
    pr.inputs['Roughness'].default_value=rough;pr.inputs['Metallic'].default_value=metallic
    t=nodes.new('ShaderNodeTexImage');t.name='BaseColor';t.label='Original base color';t.image=bpy.data.images.load(str(path),check_existing=True);t.interpolation='Linear';t.extension='REPEAT'
    m.node_tree.links.new(t.outputs['Color'],pr.inputs['Base Color'])
    return m
atlas=mat('MAT_M01_Atlas',ROOT/'Export/Textures/T_M01_Atlas_BaseColor.png')
floor_mat=mat('MAT_M01_Floor_Stone',ROOT/'Export/Textures/T_M01_Floor_Stone_BaseColor.png')
def atlas_uv(k,u,v):
    row,col=divmod(PALETTE[k] if isinstance(k,str) else k,4)
    # 12px guard band within each 256px square: no adjacent swatch at low mips.
    return ((col+(12+232*max(0,min(1,u)))/256)/4,
            (3-row+(12+232*max(0,min(1,v)))/256)/4)
def uv_mesh(mesh, swatches, materials=None):
    mesh.update()
    uv=mesh.uv_layers.new(name='UVMap')
    for idx,poly in enumerate(mesh.polygons):
        sw=swatches[idx] if isinstance(swatches,list) else swatches
        if sw=='FLOOR':
            poly.material_index=1
            for l in poly.loop_indices:
                v=mesh.vertices[mesh.loops[l].vertex_index].co
                uv.data[l].uv=(v.x+.5,v.y+.5)
            continue
        poly.material_index=0
        norm=poly.normal; axis=max(range(3),key=lambda i:abs(norm[i]))
        other=[i for i in range(3) if i!=axis]
        vs=[mesh.vertices[mesh.loops[l].vertex_index].co for l in poly.loop_indices]
        a,b=other;lowa=min(v[a] for v in vs);hiba=max(v[a] for v in vs);lowb=min(v[b] for v in vs);hibb=max(v[b] for v in vs)
        # Projection normalized over face's rectangle; retain textured corners.
        for l,v in zip(poly.loop_indices,vs):
            u=(v[a]-lowa)/max(hiba-lowa,1e-8); w=(v[b]-lowb)/max(hibb-lowb,1e-8)
            uv.data[l].uv=atlas_uv(sw,u,w)
def mesh_obj(name, verts, faces, swatches, col, floor=False):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new(name,me);col.objects.link(ob);me.materials.append(atlas)
    if floor:me.materials.append(floor_mat)
    uv_mesh(me,swatches)
    return ob
def box(col,name,bounds,swatch, bevel=0.025,transform=None):
    x0,x1,y0,y1,z0,z1=bounds
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:
        v.co.x=v.co.x*(x1-x0)+(x1+x0)/2
        v.co.y=v.co.y*(y1-y0)+(y1+y0)/2
        v.co.z=v.co.z*(z1-z0)+(z1+z0)/2
    if bevel:
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(bevel,(x1-x0)/4,(y1-y0)/4,(z1-z0)/4),segments=1,affect='EDGES',profile=.5,clamp_overlap=True)
    if transform:
        for v in bm.verts:v.co=transform(v.co)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.update();ob=bpy.data.objects.new(name,me);col.objects.link(ob);me.materials.append(atlas)
    uv_mesh(me,swatch)
    return ob
def custom(col,name,verts,faces,swatches):
    # Construction uses explicit outward winding; recalc normals without changing face order.
    ob=mesh_obj(name,verts,faces,swatches,col)
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    ob.data.update();return ob
def use_scene(scene):
    bpy.context.window.scene=scene
def join(scene,objects,name,origin=(0,0,0),root=None):
    use_scene(scene)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    if len(objects)>1:bpy.ops.object.join()
    ob=objects[0];ob.name=name;ob.data.name=name+'_Mesh'
    # Existing coordinates are in world anchor space. Translate to explicit pivot.
    delta=Vector(origin)-ob.location
    for v in ob.data.vertices:v.co-=delta
    ob.location=Vector(origin)
    if root:ob.parent=root
    return ob
def make_root(col,name):
    root=bpy.data.objects.new(name,None);root.empty_display_type='PLAIN_AXES';root.empty_display_size=.25;col.objects.link(root);return root
assets=[]
def new_asset(name, aid, static, dynamic, extent, proposed):
    scene=bpy.data.scenes.new(name);col=bpy.data.collections.new(name+'_Geometry');scene.collection.children.link(col)
    root=make_root(col,name)
    asset={'name':name,'id':aid,'scene':scene,'col':col,'root':root,'static':static,'dynamic':dynamic,'extent':extent,'proposed':proposed,'mesh':[]}
    assets.append(asset);return asset
def add_join(a,objs,name,pivot=(0,0,0)):
    ob=join(a['scene'],objs,name,pivot,a['root']);a['mesh'].append(ob);return ob
# 01 Floor. Exact 1m footprint, all boundaries vertical and no height gaps.
a=new_asset('SM_M01_Floor_Stone_1x1','env.mapkit01.floor.stone01',[],[],[1,1],[1,.12,1])
v=[(-.5,-.5,-.12),(.5,-.5,-.12),(.5,.5,-.12),(-.5,.5,-.12),(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)]
faces=[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]
ob=mesh_obj('Floor',v,faces,['mortar','stone_c','stone_c','stone_c','stone_c','FLOOR'],a['col'],floor=True);ob.parent=a['root'];a['mesh'].append(ob)
# Mortared blocks with exactly matching endpoints and cross-section.
def masonry(a,x0,x1,ycenter,transform=None,seed=0):
    col=a['col'];r=random.Random(seed);objs=[]
    def add(n,bd,sw,be=0.025):objs.append(box(col,n,bd,sw,be,transform))
    width=x1-x0; count=max(1,round(width/.52))
    # Continuous backing establishes a closed connector at exact module edges.
    add('MortarBacking',(x0,x1,ycenter-.323,ycenter+.323,.06,1.215),'mortar',0)
    add('Plinth',(x0,x1,ycenter-.36,ycenter+.36,0,.12),'stone_c',.014)
    for row in range(3):
        z0=.125+row*.337
        if count==1: edges=[x0,x1]
        else:
            edges=[x0]+[x0+i*width/count+r.uniform(-.07,.07) for i in range(1,count)]+[x1]
        for i,(l,h) in enumerate(zip(edges[:-1],edges[1:])):
            dx=.006 if i else 0;dy=.006 if i<count-1 else 0
            # Geometry trim only on mortared internal seams; connector extents exact.
            sw=r.choices(['stone_a','stone_b','stone_c','moss_stone'],[4,3,2,.4])[0]
            thick=.345+r.uniform(-.009,.009)
            add('Stone_%d_%d'%(row,i),(l+dx,h-dy,ycenter-thick,ycenter+thick,z0,z0+.321),sw,.024)
    for i in range(count):
        l=x0+i*width/count;h=x0+(i+1)*width/count
        add('Cap',(l+(.004 if i else 0),h-(.004 if i+1<count else 0),ycenter-.375,ycenter+.375,1.15,1.3),r.choice(['cap','stone_b','moss_stone','cap','cap']),.021)
    # Solid cap bedding exactly aligned to both ends, so a bevel seam is not a hole.
    add('CapBedding',(x0,x1,ycenter-.342,ycenter+.342,1.135,1.267),'mortar',0)
    return objs
a=new_asset('SM_M01_Wall_Straight_2x1','env.mapkit01.wall.straight01',[[0,0],[1,0]],[],[2,1],[2,1.3,.75])
add_join(a,masonry(a,-.5,1.5,0,seed=12),'Wall')
# L goes +X and +logical Z, which is -Blender Y. Arm length starts after shared corner.
a=new_asset('SM_M01_Wall_Corner_L_2x2','env.mapkit01.wall.corner01',[[0,0],[1,0],[0,1]],[],[2,2],[2,1.3,2])
parts=masonry(a,-.5,1.5,0,seed=12)
# local x axis becomes -Blender Y, y becomes Blender X.
parts+=masonry(a,.375,1.5,0,transform=lambda v:Vector((v.y,-v.x,v.z)),seed=21)
add_join(a,parts,'CornerWall')
# Gate uses two matching stone pillar bases and distinct visual gate leaves.
a=new_asset('SM_M01_Gate_Wood_3x1','env.mapkit01.gate.wood01',[[0,0],[2,0]],[[1,0]],[3,1],[3,2.48,.83])
col=a['col']
frame=[]
for x in [0,2]:
    # Low-poly gate shares lower wall connector cross-section, with larger
    # masonry blocks and minimal rivet geometry rather than repeating full walls.
    frame.append(box(col,'PillarCore',(x-.46,x+.46,-.323,.323,.065,2.30),'mortar',0))
    frame.append(box(col,'PillarPlinth',(x-.5,x+.5,-.36,.36,0,.12),'stone_c',.012))
    for j in range(3):
        frame.append(box(col,'PillarLower',(x-.50,x+.50,-.346,.346,.125+j*.337,.446+j*.337),['stone_a','stone_b','stone_c'][j],0))
    frame.append(box(col,'PillarWallJoin',(x-.50,x+.50,-.375,.375,1.15,1.30),'cap',.021))
    for j in range(3):
        frame.append(box(col,'PillarBlock',(x-.48,x+.48,-.36,.36,1.30+j*.30,1.588+j*.30),['stone_b','stone_a','stone_c'][j],.025))
    frame.append(box(col,'PillarCapital',(x-.5,x+.5,-.415,.415,2.20,2.48),'cap',.045))
    # Inset dark teak slat/teal ornament on the front side, restricted to pillar cell.
    frame.append(box(col,'PillarTrim',(x-.28,x+.28,-.385,-.355,1.48,1.98),'teal',0))
    frame.append(box(col,'PillarTrimTop',(x-.30,x+.30,-.405,-.35,1.99,2.055),'brass',0))
# Lintel clear passage >= 2.10m across x[.5,1.5].
frame.append(box(col,'Lintel',(.48,1.52,-.36,.36,2.16,2.42),'stone_a',.035))
frame.append(box(col,'LintelCap',(.48,1.52,-.375,.375,2.38,2.48),'cap',.018))
# brass keystone
frame.append(box(col,'Keystone',(.90,1.10,-.397,-.35,2.21,2.43),'brass',.015))
add_join(a,frame,'Frame')
def leaf(col,x0,x1,pivot,name):
    o=[];count=4
    o.append(box(col,'LeafCore',(x0+.009,x1-.009,-.104,.104,.045,2.12),'wood',0))
    for i in range(count):
        l=x0+i*(x1-x0)/count+.010;h=x0+(i+1)*(x1-x0)/count-.010
        o.append(box(col,'Plank',(l,h,-.123,.125,.055,2.12),['wood','wood_light','wood','wood_light'][i],.014))
    for h in [.28,1.12,1.88]:
        o.append(box(col,'Band',(x0+.016,x1-.016,-.145,-.117,h,h+.075),'iron',0))
        for cx in [x0+.06,x1-.06]:
            o.append(box(col,'Rivet',(cx-.020,cx+.020,-.167,-.138,h+.017,h+.057),'brass',0))
    # Keep hinge hardware in frame cell or leaf width.
    latch=x1-.09 if name.endswith('_L') else x0+.09
    o.append(box(col,'HandlePlate',(latch-.036,latch+.036,-.17,-.125,1.01,1.15),'brass',0))
    # torus ring from low-sided mesh
    vv=[];ff=[];nn=8;mm=4;cx=latch;cy=-.182;cz=1.058
    for i in range(nn):
        t=2*math.pi*i/nn
        for j in range(mm):
            s=2*math.pi*j/mm;rr=.047+.009*math.cos(s)
            vv.append((cx+rr*math.cos(t),cy+.009*math.sin(s),cz+rr*math.sin(t)))
    for i in range(nn):
        for j in range(mm):ff.append((i*mm+j,((i+1)%nn)*mm+j,((i+1)%nn)*mm+(j+1)%mm,i*mm+(j+1)%mm))
    o.append(custom(col,'Ring',vv,ff,'brass'))
    return add_join(a,o,name,pivot)
leaf(col,.50,1.0,(.50,0,0),'DoorLeaf_L');leaf(col,1.0,1.50,(1.50,0,0),'DoorLeaf_R')
# Tree segmented trunk with narrow basal root; canopy separate for later occlusion handling.
a=new_asset('SM_M01_Tree_Pine','env.mapkit01.tree.pine01',[[0,0]],[],[1,1],[2.5,4.15,2.5])
col=a['col']
def rings_obj(col,name,rings,n,sw,seed=1,triang=False):
    rr=random.Random(seed); verts=[]; faces=[]; colors=[]
    for ring in rings:
        cx,cy,z,rad=ring
        for i in range(n):
            t=2*math.pi*i/n
            ri=rad*(1+rr.uniform(-.11,.11));verts.append((cx+ri*math.cos(t),cy+ri*math.sin(t),z+rr.uniform(-.017,.017) if z>0 else z))
    faces.append(tuple(reversed(range(n))));colors.append(sw[0])
    for j in range(len(rings)-1):
        for i in range(n):
            a0=j*n+i;b0=j*n+(i+1)%n;c0=(j+1)*n+(i+1)%n;d0=(j+1)*n+i
            if triang:faces.extend([(a0,b0,c0),(a0,c0,d0)]);colors.extend([rr.choice(sw),rr.choice(sw)])
            else:faces.append((a0,b0,c0,d0));colors.append(rr.choice(sw))
    faces.append(tuple(range((len(rings)-1)*n,len(rings)*n)));colors.append(sw[-1])
    return custom(col,name,verts,faces,colors)
trunk=[rings_obj(col,'TrunkMesh',[(0,0,0,.19),(0,0,.25,.15),(.04,-.03,1.34,.13),(-.025,.03,2.75,.09),(0,.04,3.8,.035)],9,['bark','bark','bark_lite'],12)]
for i in range(5):
    t=i*2*math.pi/5+.19;u=Vector((math.cos(t),math.sin(t),0));q=Vector((-u.y,u.x,0))
    vv=[tuple(u*.11+q*.074),tuple(u*.43+q*.035),tuple(u*.45-q*.034),tuple(u*.12-q*.07),tuple(u*.15+Vector((0,0,.29)))]
    trunk.append(custom(col,'ButtressRoot',vv,[(3,2,1,0),(0,1,4),(1,2,4),(2,3,4),(3,0,4)],['bark','bark','bark_lite','bark','bark_lite']))
add_join(a,trunk,'Trunk')
def pine_tier(name,z,r,h,offset,seed):
    rr=random.Random(seed);n=18;verts=[]
    # inward under-ring, jagged branch tips, upper shoulders then tapered central crown.
    specs=[(.38,-.035), (1,0),(.64,.43*h),(.19,.87*h),(.045,h)]
    for ring,(fac,dh) in enumerate(specs):
        for i in range(n):
            angle=2*math.pi*i/n+offset
            fac2=fac*(1+(0.11 if i%2==0 else -.10) if ring==1 else 1.0)
            radius=r*fac2*(1+rr.uniform(-.035,.035))
            dz=(-.13 if i%2==0 else .065)+rr.uniform(-.045,.04) if ring==1 else rr.uniform(-.025,.025)
            verts.append((radius*math.cos(angle),radius*math.sin(angle),z+dh+dz))
    faces=[tuple(reversed(range(n)))];colors=['pine_dark']
    for j in range(len(specs)-1):
        for i in range(n):
            v0=j*n+i;v1=j*n+(i+1)%n;v2=(j+1)*n+(i+1)%n;v3=(j+1)*n+i
            faces.extend([(v0,v1,v2),(v0,v2,v3)])
            tone=rr.choice(['pine_mid','pine_dark'] if j==0 else ['pine_mid','pine_mid','pine_mid','pine_lite','pine_dark'])
            colors.extend([tone,tone])
    faces.append(tuple(range((len(specs)-1)*n,len(specs)*n)));colors.append('pine_lite')
    ob=custom(col,name,verts,faces,colors)
    # Resolve cap n-gons here, instead of letting FBX importers choose:
    # Each cap has a radial simple XY boundary but intentional Z variation.
    # Blender's deterministic ear clipping preserves all 16 valid triangles
    # per 18-sided cap. No discarded/reduced manifest geometry.
    me=ob.data;me.calc_loop_triangles()
    for p in me.polygons:
        if len(p.vertices) != n: continue
        def area_xy(ids):
            vv=[me.vertices[i].co for i in ids]
            return .5*sum(a.x*b.y-a.y*b.x for a,b in zip(vv,vv[1:]+vv[:1]))
        a=area_xy(p.vertices)
        ts=[area_xy(t.vertices) for t in me.loop_triangles if t.polygon_index==p.index]
        assert len(ts)==n-2 and all(t*a>0 for t in ts) and abs(sum(ts)-a)<1e-6
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3],quad_method='SHORT_EDGE',ngon_method='EAR_CLIP')
    bm.to_mesh(me);bm.free();me.update()
    assert all(len(p.vertices)==3 and p.area>1e-9 for p in me.polygons)
    return ob
canopy=[]
for i,(z,r,h) in enumerate([(2.10,1.18,1.05),(2.68,1.02,.96),(3.15,.76,.87),(3.60,.49,.72)]):
    canopy.append(pine_tier('NeedlesTier%d'%i,z,r,h,i*.18,90+i))
add_join(a,canopy,'Canopy')
# Mossy asymmetrical rock, one broad main boulder and a small contacting side rock.
a=new_asset('SM_M01_Rock_Moss','env.mapkit01.rock.moss01',[[0,0],[1,0]],[],[2,1],[1.9,1.08,.9])
col=a['col']
def boulder(name,cx,cy,rx,ry,height,seed):
    rr=random.Random(seed);n=9;verts=[];faces=[];colors=[]
    phases=[(.8,0),(1,.24),(.81,.70),(.43,.96)]
    angles=[(i+rr.uniform(-.13,.13))*2*math.pi/n for i in range(n)]
    for j,(fac,relz) in enumerate(phases):
        for i,t in enumerate(angles):
            d=1+rr.uniform(-.09,.09);dx=(.07 if j==3 else 0);dy=(-.04 if j==3 else 0)
            verts.append((cx+dx+math.cos(t)*rx*fac*d,cy+dy+math.sin(t)*ry*fac*d,height*relz*(1+rr.uniform(-.065,.065))))
    faces.append(tuple(reversed(range(n))));colors.append('stone_c')
    for j in range(3):
        for i in range(n):
            p=j*n+i;q=j*n+(i+1)%n;s=(j+1)*n+(i+1)%n;t=(j+1)*n+i
            faces.extend([(p,q,s),(p,s,t)])
            ch=['stone_a','stone_b','stone_c'] if j<2 else ['moss_stone','moss_stone','stone_b','stone_a']
            colors.extend([rr.choice(ch),rr.choice(ch)])
    faces.append(tuple(range(3*n,4*n)));colors.append('moss_stone')
    return custom(col,name,verts,faces,colors)
parts=[boulder('Boulder',.49,.03,.88,.42,1.07,16),boulder('BasalFragment',-.11,-.17,.28,.20,.28,19)]
add_join(a,parts,'MossRock')
# Validation/export. Source bounding boxes in logical Unity x,y,z after known basis mapping.
def vworld(obj,v): return obj.matrix_world@v.co
def bounds(objs):
    coords=[vworld(o,v) for o in objs for v in o.data.vertices]
    low=[min(v[i] for v in coords) for i in range(3)];high=[max(v[i] for v in coords) for i in range(3)]
    return low,high
def to_logical(p):return [round(p[0],6),round(p[2],6),round(-p[1],6)]
# Blender's stock exporter includes host-absolute texture paths in addition to
# relative paths. Retain only relocatable sibling paths in both FBX fields.
from io_scene_fbx import export_fbx_bin
original_gen_vid_path=export_fbx_bin._gen_vid_path
def relocatable_image_paths(img,scene_data):
    _absolute, relative=original_gen_vid_path(img,scene_data)
    return relative,relative
export_fbx_bin._gen_vid_path=relocatable_image_paths
records=[]
for a in assets:
    scene=a['scene'];use_scene(scene);bpy.context.view_layer.update()
    lo,hi=bounds(a['mesh'])
    low=to_logical([lo[0],hi[1],lo[2]]); high=to_logical([hi[0],lo[1],hi[2]])
    tris=0;parts=[]
    for ob in a['mesh']:
        me=ob.data;me.calc_loop_triangles()
        assert me.uv_layers and len(me.uv_layers.active.data)==len(me.loops),ob.name
        assert all(math.isfinite(v) and -1e-5<=v<=1.00001 for uv in me.uv_layers.active.data for v in uv.uv),ob.name
        assert all(poly.area>1e-9 for poly in me.polygons),ob.name
        tris+=len(me.loop_triangles)
        parts.append({'name':ob.name,'pivotXYZ':to_logical(ob.location),'triangles':len(me.loop_triangles),'uvLayers':len(me.uv_layers)})
    assert all(abs(x)<1e-6 for x in a['root'].location),a['name']
    assert tuple(a['root'].scale)==(1,1,1),a['name']
    if 'Floor_' in a['name']:
        assert low==[-.5,-.12,-.5] and high==[.5,0.0,.5],(low,high)
    else:
        assert abs(low[1])<.0001,(a['name'],low)
    if 'Straight_' in a['name']:assert abs(low[0]+.5)<1e-5 and abs(high[0]-1.5)<1e-5 and abs(high[1]-1.3)<1e-5
    if 'Corner_' in a['name']:assert abs(low[0]+.5)<1e-5 and abs(high[0]-1.5)<1e-5 and abs(high[2]-1.5)<1e-5
    if 'Gate_' in a['name']:assert abs(low[0]+.5)<1e-5 and abs(high[0]-2.5)<1e-5 and len(parts)==3
    if 'Tree_' in a['name']:
        tlo,thi=bounds([a['mesh'][0]])
        assert all(abs(x)<=.5+1e-6 for x in (tlo[0],tlo[1],thi[0],thi[1]))
        clo,chi=bounds([a['mesh'][1]])
        assert clo[2]>=1.90 and 3.5<=hi[2]<=4.5,(clo,hi)
    if 'Rock_' in a['name']:assert low[0]>=-.50001 and high[0]<=1.50001 and low[2]>=-.50001 and high[2]<=.50001,(low,high)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [a['root']]+a['mesh']:ob.select_set(True)
    bpy.context.view_layer.objects.active=a['root']
    path=OUT/(a['name']+'.fbx')
    # Preserve editable design basis (Blender x,-logicalZ,logicalY).
    # Unity v0.1 CI measured FBX import x,z,+y, not our logical x,z,-y.
    # Correct handedness exactly once, in temporary export meshes + child pivots.
    # Reflection has determinant -1: flip winding and recompute face normals.
    reflection=Matrix.Diagonal((1,-1,1,1))
    saved=[]
    try:
        for ob in a['mesh']:
            original=ob.data; original_loc=ob.location.copy()
            copied=original.copy();saved.append((ob,original,original_loc,copied))
            ob.data=copied;ob.location=reflection@original_loc
            # Tessellate in unchanged source coordinates, then reflect final triangles.
            bm=bmesh.new();bm.from_mesh(copied)
            bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='SHORT_EDGE',ngon_method='EAR_CLIP')
            bm.to_mesh(copied);bm.free();copied.update()
            prev_normals=[p.normal.copy() for p in copied.polygons]
            prev_coords=[v.co.copy() for v in copied.vertices]
            copied.transform(reflection);copied.flip_normals();copied.update()
            assert all((v.co-reflection@p).length<1e-6 for v,p in zip(copied.vertices,prev_coords))
            assert all(p.normal.dot(reflection.to_3x3()@q)>.999 for p,q in zip(copied.polygons,prev_normals))
            assert all(len(p.vertices)==3 and p.area>1e-9 for p in copied.polygons)
            assert len(copied.polygons)==next(p['triangles'] for p in parts if p['name']==ob.name)
            assert all(math.isfinite(v) and -1e-5<=v<=1.00001 for uv in copied.uv_layers.active.data for v in uv.uv)
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH','EMPTY'},apply_unit_scale=True,global_scale=1.0,apply_scale_options='FBX_SCALE_NONE',axis_forward='-Z',axis_up='Y',bake_space_transform=False,add_leaf_bones=False,use_mesh_modifiers=True,mesh_smooth_type='FACE',path_mode='RELATIVE',embed_textures=False,bake_anim=False)
    finally:
        for ob,original,loc,copied in saved:
            ob.data=original;ob.location=loc;bpy.data.meshes.remove(copied)
        bpy.context.view_layer.update()
    rec={'assetId':a['id'],'model':'Export/FBX/'+path.name,'source':'Source/Blender/MapKit01.blend','sourceScene':scene.name,'anchor':'center_of_first_cell','rootPivotXYZ':[0,0,0],'allowedYawDegrees':[0,90,180,270],'moduleExtentXZ':a['extent'],'staticFootprint':a['static'],'dynamicFootprint':a['dynamic'],'visualBoundsXYZ':{'min':low,'max':high,'size':[round(h-l,6) for l,h in zip(low,high)]},'triangles':tris,'parts':parts,'textures':['Export/Textures/T_M01_Atlas_BaseColor.png']+(['Export/Textures/T_M01_Floor_Stone_BaseColor.png'] if 'Floor_' in a['name'] else []),'provenance':'Original procedural editable Blender geometry and original deterministic base-color textures, no external model assets','sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    if 'Tree_' in a['name']:rec['canopyMinimumHeightMeters']=round(clo[2],6)
    records.append(rec);print('VALID ASSET',a['name'],low,high,'tris',tris,flush=True)
(MAN/'mapkit01.json').write_text(json.dumps({'schemaVersion':1,'kitVersion':'0.2','unitMeters':1,'unityAxes':'XYZ Y-up logical XZ, intended Unity +X/+Z; editable Blender (x,-z,y), export copy mirrored in Blender Y, FBX roundtrip Blender (x,+z,y), no negative root scale','exportTopology':'Explicit triangles only; source canopy cap ear clipping; reflected outward winding; Unity actual verification pending','notes':'This is asset handoff metadata, not runtime MapData schema. Unity v0.1 CI reported reversed Z and discarded canopy polygon; v0.2 corrects both in exports. Actual Unity v0.2 import still required.','assets':records},ensure_ascii=False,indent=2))
# Assembled scene is a visual seam and scale-check fixture, not a final playable Unity scene.
use_scene(assembly)
def instance(a,name,x,z,angle=0,scene=assembly):
    ob=bpy.data.objects.new(name,None);ob.instance_type='COLLECTION';ob.instance_collection=a['col'];scene.collection.objects.link(ob);ob.location=(x,-z,0);ob.rotation_euler.z=math.radians(-angle);return ob
for z in range(7):
    for x in range(11):instance(assets[0],f'Tile_{x}_{z}',x,z)
# End-to-end walls, gate and corner directly meet.
instance(assets[1],'Wall_A',0,5)
instance(assets[1],'Wall_B',2,5)
instance(assets[3],'Gate_Closed',4,5)
instance(assets[1],'Wall_C',7,5)
instance(assets[2],'L_Return',9,5,90)
instance(assets[4],'Pine',7,1)
instance(assets[5],'Moss_Rock',1,1)
instance(assets[4],'Pine_2',10,1)
# An exact reference-height neutral pawn (preview-only, never exported).
refmat=bpy.data.materials.new('Preview_Adventurer_Teal');refmat.diffuse_color=(.03,.21,.19,1);refmat.use_nodes=True;refmat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.03,.21,.19,1)
def pawn_cube(name,loc,scale):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(refmat)
pawn_cube('ReferencePawn_Body',(4.2,-2.1,.65),(.4,.29,1.3))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.225,location=(4.2,-2.1,1.525));o=bpy.context.object;o.name='ReferencePawn_Head';o.data.materials.append(refmat)

# Render utility, actual orthographic meshes in all views. Rendering is separated from modelling.
def setup_render(scene,orientation,center,scale,res=(600,600),eevee=True):
    use_scene(scene)
    # create temporary camera/light only in scene, source collections remain unedited
    camdat=bpy.data.cameras.new('PreviewCam');cam=bpy.data.objects.new('PreviewCam',camdat);scene.collection.objects.link(cam)
    ctr=Vector(center);dir=Vector(orientation).normalized();cam.location=ctr+dir*max(12,scale*2)
    cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
    camdat.type='ORTHO';camdat.ortho_scale=scale;camdat.lens=50;scene.camera=cam
    world=bpy.data.worlds.new('PreviewWorld');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.16,.125,.105,1);world.node_tree.nodes['Background'].inputs[1].default_value=.75;scene.world=world
    scene.render.resolution_x=res[0];scene.render.resolution_y=res[1];scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.view_settings.view_transform='AgX' if eevee else 'Standard'
    scene.view_settings.exposure=-.52 if eevee else 0
    if eevee:
        scene.render.engine='BLENDER_EEVEE_NEXT'
        if hasattr(scene,'eevee'):scene.eevee.taa_render_samples=16
        def light(n,loc,power,size,color):
            d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color;o=bpy.data.objects.new(n,d);scene.collection.objects.link(o);o.location=Vector(center)+Vector(loc);o.rotation_euler=(Vector(center)-o.location).to_track_quat('-Z','Y').to_euler();return o
        lights=[light('Key',(2,-4,6),900,4,(1,.83,.65)),light('Fill',(-4,-1,3),320,5,(.65,.78,1)),light('Rim',(2,5,5),450,4,(1,.86,.64))]
    else:
        scene.render.engine='BLENDER_WORKBENCH'
        scene.display.shading.light='STUDIO';scene.display.shading.studio_light='paint.sl'
        scene.display.shading.color_type='TEXTURE';scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='BOTH';scene.display.shading.curvature_ridge_factor=1.3;scene.display.shading.curvature_valley_factor=1.15
        scene.display.shading.show_shadows=True;scene.display.shading.show_specular_highlight=False
        scene.display.shading.background_type='WORLD';world.color=(.23,.215,.20)
        lights=[]
    return cam,lights
def render(scene,name,orientation,center,scale,res=(600,600),eevee=True):
    cam,lights=setup_render(scene,orientation,center,scale,res,eevee)
    scene.render.filepath=str(P/name);bpy.ops.render.render(write_still=True)
    for ob in [cam]+lights:bpy.data.objects.remove(ob,do_unlink=True)
    print('RENDER',name,flush=True)
# Source save first to guarantee actual editable asset project even if preview rendering is interrupted.
use_scene(assembly)
source_path=ROOT/'Source/Blender/MapKit01.blend'
# Save once to establish the relative path base, then pack the textures.
bpy.ops.wm.save_as_mainfile(filepath=str(source_path),compress=True)
for img in bpy.data.images:
    if img.source=='FILE':
        img.filepath='//../../Export/Textures/'+Path(img.filepath).name
        img.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(source_path),compress=True)
if '--no-renders' in sys.argv:
    print('DONE ASSETS',len(records),flush=True)
    sys.exit(0)
# Render 3/4 preview of each real asset, plus front/top/side technical views.
for idx,a in enumerate(assets):
    sc=a['scene'];use_scene(sc);bpy.context.view_layer.update()
    lo,hi=bounds(a['mesh']);center=[(l+h)/2 for l,h in zip(lo,hi)]
    mx=max(h-l for l,h in zip(lo,hi)); scale=mx*1.42
    n=f'{idx+1:02d}'
    render(sc,n+'_iso.png',(4,-7,5),center,scale,(640,640),True)
    if idx==3:
        a['mesh'][1].rotation_euler.z=math.radians(-90);a['mesh'][2].rotation_euler.z=math.radians(90)
        render(sc,'04_open.png',(4,-7,5),center,scale,(640,640),True)
        a['mesh'][1].rotation_euler.z=0;a['mesh'][2].rotation_euler.z=0
    for label,angle in [('front',(0,-1,0)),('side',(1,0,0)),('top',(0,0,1))]:
        render(sc,n+'_'+label+'.png',angle,center,scale,(420,420),False)
# Assembly preview. Add supporting studio floor below the construction.
use_scene(assembly)
bgmat=bpy.data.materials.new('Preview_StudioGround');bgmat.diffuse_color=(.13,.12,.10,1);bgmat.use_nodes=True;bgmat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.13,.12,.10,1)
bpy.ops.mesh.primitive_plane_add(size=200,location=(4.5,-3,-.127));stage=bpy.context.object;stage.name='StudioGround';stage.data.materials.append(bgmat)
render(assembly,'Assembly_Orthographic.png',(5,-8,7),(5,-3,1.0),15.5,(1440,1000),True)
print('DONE ASSETS',len(records),flush=True)
