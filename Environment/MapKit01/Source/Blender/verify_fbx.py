"""Reimport shipped FBXs, independently verify mesh data, scale, transforms,
connector bounds, composition and logical sample footprint. Blender only.
Unity import/playmode intentionally pending; does not claim Unity validation."""
import bpy,bmesh,math,json,hashlib
from pathlib import Path
from mathutils import Vector, kdtree
ROOT=Path(__file__).resolve().parents[2];manifest=json.loads((ROOT/'Manifest/mapkit01.json').read_text())
report={'blenderVersion':bpy.app.version_string,'verification':'FBX reimport / exact source bounds / UV / triangles / pivot / connection rules; not Unity','models':[],'checks':[]}
def xyz(p):return [p[0],p[2],p[1]]
def original_xyz(p):return [p[0],p[2],-p[1]]
def almost(a,b,tol=2e-5):return all(abs(x-y)<=tol for x,y in zip(a,b))
def assert_near(a,b,msg):assert almost(a,b),(msg,a,b)
# Record design-space vertices, then compare source vs reflected FBX independently.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/Blender/MapKit01.blend'))
source={}
def volume(obj,triangulate=False):
    m=obj.data
    if triangulate:
        m=m.copy();bm=bmesh.new();bm.from_mesh(m)
        bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='SHORT_EDGE',ngon_method='EAR_CLIP')
        bm.to_mesh(m);bm.free();m.update()
    m.calc_loop_triangles()
    vv=[obj.matrix_world@v.co for v in m.vertices]
    result=sum(vv[t.vertices[0]].dot(vv[t.vertices[1]].cross(vv[t.vertices[2]]))/6 for t in m.loop_triangles)
    if triangulate:bpy.data.meshes.remove(m)
    return result
for rec in manifest['assets']:
    sc=bpy.data.scenes[rec['sourceScene']]
    bpy.context.window.scene=sc;bpy.context.view_layer.update()
    source[rec['assetId']]={o.name:([original_xyz(o.matrix_world@v.co) for v in o.data.vertices],volume(o,True)) for o in sc.objects if o.type=='MESH'}
for rec in manifest['assets']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=ROOT/rec['model']
    bpy.ops.import_scene.fbx(filepath=str(p),use_image_search=True)
    bpy.context.view_layer.update()
    objs=[ob for ob in bpy.context.scene.objects if ob.type=='MESH']
    parents=[o for o in bpy.context.scene.objects if o.type=='EMPTY' and o.parent is None]
    assert len(parents)==1,(p,len(parents))
    root=parents[0]
    assert_near(xyz(root.matrix_world.translation),[0,0,0],rec['assetId']+' root pivot')
    assert_near(tuple(root.scale),[1,1,1],rec['assetId']+' root scale')
    assert all(abs(root.matrix_world[i][j]-(1 if i==j else 0))<2e-5 for i in range(3) for j in range(3)),root.matrix_world
    coords=[xyz(ob.matrix_world@v.co) for ob in objs for v in ob.data.vertices]
    lo=[min(v[i] for v in coords) for i in range(3)];hi=[max(v[i] for v in coords) for i in range(3)]
    assert_near(lo,rec['visualBoundsXYZ']['min'],rec['assetId']+' min')
    assert_near(hi,rec['visualBoundsXYZ']['max'],rec['assetId']+' max')
    tris=0;parts={}
    for ob in objs:
        me=ob.data;me.calc_loop_triangles()
        assert me.uv_layers and len(me.uv_layers.active.data)==len(me.loops),(rec['assetId'],ob.name,'UV')
        assert all(math.isfinite(c) and -.00001<=c<=1.00001 for l in me.uv_layers.active.data for c in l.uv)
        assert all(len(poly.vertices)==3 and poly.area>1.e-9 for poly in me.polygons)
        expected,source_volume=source[rec['assetId']][ob.name]
        actual=[xyz(ob.matrix_world@v.co) for v in me.vertices]
        def kd(points):
            t=kdtree.KDTree(len(points))
            for j,v in enumerate(points):t.insert(Vector(v),j)
            t.balance();return t
        raw=kd(expected);imported=kd(actual)
        assert all(raw.find(Vector(v))[2]<2e-5 for v in actual)
        assert all(imported.find(Vector(v))[2]<2e-5 for v in expected)
        # Determinant -1 plus reversed winding preserves signed mesh volume.
        # Identical explicit triangulation is applied in source before reflection.
        assert abs(volume(ob)-source_volume)<max(.00001,abs(source_volume)*.00001),(ob.name,volume(ob),source_volume)
        part=next(p for p in rec['parts'] if p['name']==ob.name)
        assert len(me.polygons)==part['triangles']
        assert all(v.co.length<1.e5 for v in me.vertices)
        assert me.materials
        tris+=len(me.loop_triangles)
        parts[ob.name]=xyz(ob.matrix_world.translation)
    assert tris==rec['triangles'],(rec['assetId'],tris,rec['triangles'])
    assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256']
    for part in rec['parts']:
        assert part['name'] in parts,(p,part['name'],parts.keys())
        assert_near(parts[part['name']],part['pivotXYZ'],rec['assetId']+' '+part['name'])
    # Relative textures must load from the repo's sibling Textures directory.
    images=[img for img in bpy.data.images if img.source=='FILE']
    assert images and all(img.has_data or img.size[0]>0 for img in images),[img.filepath for img in images]
    if 'corner' in rec['assetId']:
        assert not any(v[0]>.50002 and v[2]>.50002 for v in coords),'L concavity invaded'
        def rot(x,z,k):
            for _ in range(k):x,z=z,-x
            return x,z
        for k in range(4):
            rotated=[rot(v[0],v[2],k) for v in coords]
            cells={tuple(rot(*v,k)) for v in rec['staticFootprint']}
            assert all(any(abs(x-cx)<=.50002 and abs(z-cz)<=.50002 for cx,cz in cells) for x,z in rotated)
            assert all(any(abs(x-cx)<.49 and abs(z-cz)<.49 for x,z in rotated) for cx,cz in cells)
    if 'gate' in rec['assetId']:
        frame=next(o for o in objs if o.name=='Frame')
        # The frame's pass-through center never contains solid vertices below lintel.
        frame_points=[xyz(frame.matrix_world@v.co) for v in frame.data.vertices]
        assert not any(.50002<v[0]<1.49998 and v[1]<2.15998 for v in frame_points),'Gate passage obstructed'
        assert {'DoorLeaf_L','DoorLeaf_R'}<=set(parts)
        assert_near(parts['DoorLeaf_L'],[.5,0,0],'left hinge')
        assert_near(parts['DoorLeaf_R'],[1.5,0,0],'right hinge')
        # Closed leaf spans passage. Opposite +/-90-degree Unity yaw opens
        # both to the same side; the passage keeps a central clear strip.
        for leaf,sign in [('DoorLeaf_L',1),('DoorLeaf_R',-1)]:
            o=next(o for o in objs if o.name==leaf);px,py,pz=parts[leaf]
            ps=[xyz(o.matrix_world@v.co) for v in o.data.vertices]
            assert all(.49998<=x<=1.50002 for x,y,z in ps)
            opened=[(px+sign*(z-pz),y,pz-sign*(x-px)) for x,y,z in ps]
            assert all(abs(x-px)<=.251 for x,y,z in opened)
            assert min(z for x,y,z in opened)<-.45
            assert not any(.76<x<1.24 for x,y,z in opened)
    if 'tree' in rec['assetId']:
        assert {'Trunk','Canopy'}<=set(parts)
        trunk=next(o for o in objs if o.name=='Trunk')
        assert all(abs(xyz(trunk.matrix_world@v.co)[0])<=.50001 and abs(xyz(trunk.matrix_world@v.co)[2])<=.50001 for v in trunk.data.vertices)
        canopy=next(o for o in objs if o.name=='Canopy')
        clearance=min(xyz(canopy.matrix_world@v.co)[1] for v in canopy.data.vertices)
        assert clearance>=1.90 and abs(clearance-rec['canopyMinimumHeightMeters'])<2e-5
        assert 3.5<=hi[1]<=4.5
    report['models'].append({'assetId':rec['assetId'],'reimportTriangles':tris,'boundsMinXYZ':[round(v,6) for v in lo],'boundsMaxXYZ':[round(v,6) for v in hi],'pivotXYZ':[round(v,6) for v in xyz(root.matrix_world.translation)],'parts':sorted(parts),'textures':[Path(i.filepath).name for i in images],'allFacesTriangles':True,'sourceGeometryMatched':True,'passed':True})
    print('ROUNDTRIP PASS',rec['assetId'],tris,flush=True)
assets={r['assetId'].split('.')[-2]+'_'+r['assetId'].split('.')[-1]:r for r in manifest['assets']}
wall=assets['wall_straight01'];corner=assets['wall_corner01'];gate=assets['gate_wood01']
assert wall['visualBoundsXYZ']['max'][0]==1.5 and wall['visualBoundsXYZ']['min'][0]+2==1.5
assert corner['visualBoundsXYZ']['max'][0]==1.5 and corner['visualBoundsXYZ']['max'][2]==1.5
assert gate['visualBoundsXYZ']['min'][0]==-.5 and gate['visualBoundsXYZ']['max'][0]==2.5
# Actual assembly placement footprint, with 90-degree rule. Only disjoint static/closed gate cells.
placements=[(wall,(0,5),0),(wall,(2,5),0),(gate,(4,5),0),(wall,(7,5),0),(corner,(9,5),1),(assets['tree_pine01'],(7,1),0),(assets['tree_pine01'],(10,1),0),(assets['rock_moss01'],(1,1),0)]
def rotate(p,k):
    x,z=p
    for _ in range(k):x,z=z,-x
    return x,z
static=set();dyn=set()
for a,(x,z),k in placements:
    for fld,dest in [('staticFootprint',static),('dynamicFootprint',dyn)]:
        for p in a[fld]:
            q=rotate(p,k); pq=(x+q[0],z+q[1])
            assert 0<=pq[0]<11 and 0<=pq[1]<7
            assert pq not in static|dyn,('Duplicate assembly occupied cell',pq)
            dest.add(pq)
assert dyn=={(5,5)}
report['checks']=[{'test':'six real FBX roundtrip dimensions, explicit triangles, UV, materials, pivots, source/export coordinates and signed volume','passed':True},{'test':'straight wall end planes and L corner +Z geometry all four rotations','passed':True},{'test':'door independent hinge pivots, opposite yaw opens both to one side and preserves central clear strip; no static geometry below 2.16m','passed':True},{'test':'tree trunk enclosed within anchor cell; entire separate canopy >=1.90m, no discarded faces (Blender)','passed':True},{'test':'assembly placement disjoint and within 11x7; gate dynamic center (5,5)','passed':True}]
(ROOT/'Manifest'/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print('VERIFY 6/6, five checks PASS',flush=True)
