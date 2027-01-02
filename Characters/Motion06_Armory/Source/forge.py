"""用兵器建模源导出独立可编辑模型、GLB，回读核对三角形和轴向。"""
from pathlib import Path
import sys,math,json
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import ART,ARMS,records
import arms,craft,tailor

def export(folder,ritual=False,large=False):
    """独立场景保留主光和相机。GLB 只含成品网格。"""
    data=records()
    if large:
        import ritual_size
        ritual=True
    if ritual:import instruments
    for j in range(18 if ritual else 9,27):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc=bpy.context.scene
        rig_name=instruments.NAMES[j-18] if ritual else ARMS[j]
        code=data[ARMS[j]]['id']
        draft=folder/('Mage' if j<18 else 'Taoist')/('Instruments04' if large else 'Instruments' if ritual else 'Weapons')/code
        draft.mkdir(parents=True,exist_ok=True)
        dst=draft/code
        if any((draft/(code+ext)).exists() for ext in ['.blend','.glb']):raise FileExistsError(dst)
        materials=craft.palette()
        # GLB 采用恒定 PBR 参数。制作场景仍保留独立的高频材质细节。
        for name,m in materials.items():
            bs=m.node_tree.nodes['Principled BSDF']
            for k in ('Base Color','Normal'):
                for link in list(bs.inputs[k].links):m.node_tree.links.remove(link)
            m.use_backface_culling=False
        if ritual:
            o=bpy.data.objects.new(rig_name,instruments.make_mesh(materials,j-18))
            sc.collection.objects.link(o)
            if large:measure=ritual_size.resize(o.data,j-18)
        else:o=arms.forge(sc.collection,materials,j)
        o['item_id']=code;o['grip_axis']='+Z';o['label']=rig_name
        o.select_set(True);bpy.context.view_layer.objects.active=o
        low=min(v.co.z for v in o.data.vertices)
        high=max(v.co.z for v in o.data.vertices)
        length=high-low
        sc.name=rig_name
        sc.unit_settings.system='METRIC'
        sc.render.resolution_x=1024 if ritual else 640;sc.render.resolution_y=1120;sc.render.resolution_percentage=100
        sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.max_bounces=2
        world=bpy.data.worlds.new('青墨');sc.world=world
        world.color=(.031,.048,.071)
        camera=bpy.data.cameras.new('正面')
        camera.type='ORTHO';camera.ortho_scale=length*1.13
        if ritual:
            camera.ortho_scale=max(camera.ortho_scale,max(abs(v.co.x) for v in o.data.vertices)*2.48)
        cam=bpy.data.objects.new('正面',camera);sc.collection.objects.link(cam)
        cam.location=(0,4,(high+low)/2);cam.rotation_euler=(math.pi/2,0,math.pi)
        sc.camera=cam
        for v,power in [((1.6,2.2,2.2),127),((-1.9,1,1),73),((1,-1.6,.34),88)]:
            lamp=bpy.data.lights.new('灯','AREA')
            light=bpy.data.objects.new('灯',lamp);sc.collection.objects.link(light)
            light.location=v;light.rotation_euler=(cam.location*.0-light.location).to_track_quat('-Z','Y').to_euler()
            lamp.energy=power;lamp.size=1.65
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    space=area.spaces.active
                    space.region_3d.view_perspective='CAMERA'
                    space.overlay.show_overlays=False
                    space.shading.color_type='MATERIAL'
        bpy.ops.wm.save_as_mainfile(filepath=str(dst)+'.blend',compress=True,copy=True)
        bpy.ops.export_scene.gltf(filepath=str(dst)+'.glb',export_format='GLB',use_selection=True,export_yup=True,
                                  export_animations=False,export_extras=True,export_cameras=False,export_lights=False)
        info=verify(dst,o)
        info.update(item=code,name=rig_name,grip_m=[0,0,0],tip_m=high,butt_m=low)
        if ritual:info.update(type=instruments.TYPES[j-18],roll_deg=instruments.ROLL[j-18],source_label=ARMS[j])
        if large:info.update(head_roll_deg=ritual_size.PROFILES[j-18][3],revision=4,dimensions=measure)
        (draft/'Validation.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print('VERIFIED',code,len(o.data.loop_triangles),flush=True)


def verify(dst,obj):
    """GLB 轴向为 x,z,-y，并检验真实导出点集及索引数量。"""
    import struct,numpy as np
    buf=Path(str(dst)+'.glb').read_bytes()
    magic,ver,n,jsonlen,chunk=struct.unpack_from('<4sIIII',buf)
    assert magic==b'glTF' and ver==2 and n==len(buf)
    doc=json.loads(buf[20:20+jsonlen])
    assert len(doc['meshes'])==1
    pos=[];count=0
    for primitive in doc['meshes'][0]['primitives']:
        count+=doc['accessors'][primitive['indices']]['count']
        a=doc['accessors'][primitive['attributes']['POSITION']]
        view=doc['bufferViews'][a['bufferView']]
        start=28+jsonlen+view.get('byteOffset',0)+a.get('byteOffset',0)
        pos.append(np.frombuffer(buf,dtype='<f4',count=a['count']*3,offset=start).reshape(-1,3))
    raw=np.array([v.co[:]for v in obj.data.vertices])
    x=np.unique(np.round(raw[:,[0,2,1]]*[1,1,-1],6),axis=0)
    y=np.unique(np.round(np.concatenate(pos).astype(float),6),axis=0)
    assert np.array_equal(x,y) and count==len(obj.data.loop_triangles)*3
    return dict(vertices=len(raw),triangles=count//3,materials=len(doc['materials']),glb_verified=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    export(Path(args[0]),'--ritual' in args,'--large' in args)
