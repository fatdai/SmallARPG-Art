"""从磁盘重开 blend，检查网格、法线、尺寸、贴图，再清空临时场景回导 GLB。"""
import bpy,bmesh,sys,json,struct,hashlib
from mathutils.bvhtree import BVHTree
from pathlib import Path
import numpy as np

folder,source,length=sys.argv[sys.argv.index('--')+1:]
folder=Path(folder)
scene=bpy.context.scene
asset=scene.name
code=int(folder.parent.name[:2])
models=sorted([o for o in scene.objects if o.type=='MESH'],key=lambda o:o.name)
assert Path(bpy.data.filepath).resolve()==(folder/(asset+'.blend')).resolve()
assert scene['SourceSHA256']==hashlib.sha256(Path(source).read_bytes()).hexdigest()
assert bpy.data.texts[0].as_string()==(folder/'Build.py').read_text('utf-8')
assert len([o for o in scene.objects if o.type=='CAMERA'])==6
assert scene.unit_settings.scale_length==1 and scene.unit_settings.system=='METRIC'
assert len({o.data.materials[0].name for o in models})==1
material=models[0].data.materials[0]
bsdf=material.node_tree.nodes.get('Principled BSDF')
plugs=['Base Color','Metallic','Roughness','Normal']
if code>=6:plugs+=['Emission Color']
assert all(bsdf.inputs[s].is_linked for s in plugs)
maps={n.image.name:n.image for n in material.node_tree.nodes if n.type=='TEX_IMAGE'}
assert len(maps)==(4 if code>=6 else 3)
for im in maps.values():
    assert im.packed_file and im.packed_file.size>0 and im.size[:]==(2048,2048)
    assert im.colorspace_settings.name==('Non-Color' if im.name.endswith(('ORM','Normal')) else 'sRGB')

# 拓扑与几何从实际三角化数据复核，每个独立零件都应闭合且外法线一致。
def inspect(models):
    bounds={}
    trees=[]
    tri=0
    allpoints=[]
    bad=[]
    for ob in models:
        m=ob.data
        assert ob.location.length<1e-6 and np.allclose(ob.scale[:],[1,1,1]),ob.name
        assert np.allclose(ob.matrix_world,np.eye(4),atol=1e-6),ob.name
        assert m.uv_layers.active.name=='Atlas'
        m.calc_loop_triangles()
        tri+=len(m.loop_triangles)
        m.calc_tangents(uvmap='Atlas')
        coords=np.asarray([v.co[:] for v in m.vertices])
        allpoints.append(coords)
        bounds[ob.name]=np.stack([coords.min(0),coords.max(0)]).round(7).tolist()
        assert np.isfinite(coords).all() and np.ptp(coords,0).min()>0,ob.name
        bm=bmesh.new()
        bm.from_mesh(m)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges),ob.name
        assert bm.calc_volume(signed=True)>0,ob.name
        tree=BVHTree.FromBMesh(bm,epsilon=0)
        trees.append(tree)
        fs=[{v.index for v in f.verts} for f in bm.faces]
        crossings=[(a,b) for a,b in tree.overlap(tree) if a<b and fs[a].isdisjoint(fs[b])]
        if crossings:bad.append([ob.name,len(crossings)])
        bm.free()
        assert all(l.tangent.length>.99 and abs(l.tangent.dot(l.normal))<.002 and l.normal.length>.99 for l in m.loops),ob.name
        uv=[p.vector for p in m.uv_layers.active.uv]
        assert all(0<a<1 and 0<b<1 for a,b in uv)
        for f in m.loop_triangles:
            a,b,c=[uv[i] for i in f.loops]
            assert abs((b-a).cross(c-a))>1e-14 and f.area>1e-14,(ob.name,f.index,f.area)
    vertices=np.concatenate(allpoints)
    dims=np.ptp(vertices,axis=0)
    assert abs(dims[2]-float(length))<.00005
    assert vertices[:,2].max()>0 and vertices[:,2].min()<0
    if code in (6,8,9): assert abs(dims[0]-{6:.665,8:.7875,9:.875}[code])<.00005
    if code in (2,7):
        assert abs(np.ptp(allpoints[0][:,0])-{2:.086625,7:.21}[code])<.00005
    # 用横截面检查世界原点是否被握持部件包围。
    axes=[i for i,o in enumerate(models) if all(a<0<b for a,b in zip(*bounds[o.name]))]
    assert axes,'pivot outside handle bounds'
    matches=[]
    for i in axes:
        hits=[trees[i].ray_cast((0,0,0),ray)[3] for ray in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0))]
        if all(x is not None and x>.005 for x in hits) and abs(hits[0]-hits[1])<.001 and abs(hits[2]-hits[3])<.001:
            matches.append(i)
    assert matches,'grip section not centered'
    # 检查各个外壳是否相接。铆钉、镶边与底座按装配关系有意嵌合。
    connected={0}
    while True:
        n=len(connected)
        for j in range(len(trees)):
            if j not in connected and any(trees[j].overlap(trees[a]) for a in connected):
                connected.add(j)
        if n==len(connected):break
    gaps=[o.name for i,o in enumerate(models) if i not in connected]
    print('Inspection',asset,tri,'tris',len(models),'meshes',dims,'internal crossings',bad,'not joined',gaps)
    return tri,bounds,dims,bad,gaps

tri,bounds,dims,bad,gaps=inspect(models)
glb=folder/(asset+'.glb')
raw=glb.read_bytes()
assert struct.unpack_from('<4sII',raw,0)==(b'glTF',2,len(raw))
n=struct.unpack_from('<I',raw,12)[0]
spec=json.loads(raw[20:20+n])
assert len(spec['materials'])==1 and len(spec['meshes'])==len(models)==len(spec['nodes'])
assert len(spec['images'])==len(maps)
for im in spec['images']:
    view=spec['bufferViews'][im['bufferView']]
    pos=28+n+view['byteOffset']
    assert raw[pos:pos+view['byteLength']]==maps[im['name']].packed_file.data,im['name']
mat=spec['materials'][0]
assert 'metallicRoughnessTexture' in mat['pbrMetallicRoughness'] and 'normalTexture' in mat
if code>=6:assert 'emissiveTexture' in mat
for mesh in spec['meshes']:
    for p in mesh['primitives']:
        assert set(('POSITION','NORMAL','TEXCOORD_0','TANGENT'))<=p['attributes'].keys()
        for tag in ('POSITION','NORMAL','TANGENT'):
            ac=spec['accessors'][p['attributes'][tag]]
            buf=spec['bufferViews'][ac['bufferView']]
            count=4 if tag=='TANGENT' else 3
            arr=np.frombuffer(raw,'<f4',ac['count']*count,28+n+buf.get('byteOffset',0)+ac.get('byteOffset',0)).reshape(-1,count)
            assert np.isfinite(arr).all()
            if tag!='POSITION':assert np.allclose(np.linalg.norm(arr[:,:3],axis=1),1,atol=.001)
report={'item':scene['item_id'],'asset':asset,'length_cm':round(100*dims[2],4),'width_cm':round(100*dims[0],4),
        'depth_cm':round(100*dims[1],4),'grip_cm':round(100*scene['Grip_clearance_m'],3),
        'triangles':tri,'meshes':len(models),'materials':1,'textures':list(maps.keys()),'texture_size':2048,
        'origin':[0,0,0],'main_axis':'+Z','front':'-Y','topology':'manifold / outward','uv_tangents':'pass',
        'gaps':gaps,'self_intersections':bad,'part_bounds_m':bounds,'reference':Path(source).name,'source_sha256':scene['SourceSHA256'],
        'blender':bpy.app.version_string,'blend_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        'glb_sha256':hashlib.sha256(raw).hexdigest()}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(glb))
readback=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(readback)==len(bounds)
assert sum(len(o.data.loop_triangles) for o in readback)==tri
for o in readback:
    xyz=np.array([(o.matrix_world@v.co)[:] for v in o.data.vertices])
    assert np.allclose([xyz.min(0),xyz.max(0)],bounds[o.name],atol=1e-6),o.name
    assert o.location.length<1e-6
assert all(im.size[:]==(2048,2048) for im in bpy.data.images if im.type=='IMAGE')
report['glb_reimport']='passed'
(folder/'Validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('Reload and material check complete:',asset,'textures',len(maps))
if bad or gaps:print('Review required before acceptance.')

