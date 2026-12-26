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
atlas=mat('MAT_M02_Atlas',ROOT/'Export/Textures/T_M02_Atlas_BaseColor.png')
floor_mat=mat('MAT_M02_Terrain',ROOT/'Export/Textures/T_M02_Terrain_BaseColor.png')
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
