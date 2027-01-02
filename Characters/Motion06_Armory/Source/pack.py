"""把 Blender 原骨架、衣装、握点、修形及武器打成离线预览数据。"""
import bpy,sys,json,base64,gzip
from pathlib import Path
import numpy as np
from mathutils import Quaternion
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from catalog import ROOT,DRESS,ARMS,SUITED,GROUPS,records

# 72 字节一个顶点。位置、法线、UV 浮点，四骨、权重、颜色和参数各四字节。
VERT=np.dtype([('geo','<f4',(8,)),('color','u1',(4,)),('bone','u1',(4,)),('weight','u1',(4,)),('params','u1',(4,)),('morph','<i2',(12,))])
assert VERT.itemsize==72


def read(collection,key,size,dtype='f4'):
    """批量取出 Blender 数据。"""
    a=np.empty((len(collection),size),dtype=dtype)
    collection.foreach_get(key,a.ravel())
    return a


def bin64(blob):
    """按组压缩，浏览器只装入选中的衣服及武器。"""
    return base64.b64encode(gzip.compress(blob,compresslevel=4,mtime=0)).decode('ascii')


def texture(material):
    """沿用角色和武器已打包的本色。"""
    node=material.node_tree.nodes.get('Principled BSDF')
    if node and node.inputs['Base Color'].is_linked:
        source=node.inputs['Base Color'].links[0].from_node
        if source.type=='TEX_IMAGE':return source.image
    return None


def mesh_data(o,names,mode):
    """导出绑定空间网格及可见面，武器统一使用挂点矩阵。"""
    mesh=o.data
    li=read(mesh.loop_triangles,'loops',3,'i4')
    ids=read(mesh.loop_triangles,'material_index',1,'i4').ravel()
    vi=read(mesh.loops,'vertex_index',1,'i4').ravel()
    n=len(mesh.vertices)
    weights=np.zeros((n,4),'u1')
    bones=np.zeros_like(weights)
    if mode=='weapon':
        bones[:,0]=25
        weights[:,0]=255
    else:
        groups=[names.index(g.name) if g.name in names else -1 for g in o.vertex_groups]
        vis=np.zeros(n,bool)
        mask=next((m.vertex_group for m in o.modifiers if m.type=='MASK' and m.show_viewport),None)
        gindex=o.vertex_groups[mask].index if mask else None
        for v in mesh.vertices:
            vg=[(groups[g.group],g.weight) for g in v.groups if groups[g.group]>=0 and g.weight>0]
            if mask:vis[v.index]=any(g.group==gindex and g.weight>.5 for g in v.groups)
            assert 0<len(vg)<=4 and abs(sum(q for _,q in vg)-1)<.0001,(o.name,v.index,vg)
            for index,(name,w) in enumerate(sorted(vg,key=lambda x:-x[1])):
                bones[v.index,index]=name
                weights[v.index,index]=round(w*255)
        if mask:
            flag=vis[vi[li]].all(1)
            li=li[flag];ids=ids[flag]
    colors=[]
    params=[]
    is_dq=any(m.type=='ARMATURE' and m.use_deform_preserve_volume for m in o.modifiers)
    contact=any(m.type=='NODES' for m in o.modifiers)
    for m in mesh.materials:
        rgb=np.array(m.diffuse_color[:3])
        metal=m.metallic
        rough=m.roughness
        glow=0.
        if mode=='weapon' and texture(m):
            metal=.63;rough=.31
        if m.name.endswith('ember'):glow=1.
        if any(m.name.endswith(k) for k in ['sky','pink','crystal']):glow=.39
        colors.append([*np.maximum(rgb,0)**(1/2.2),metal])
        params.append([rough,int(is_dq),int(contact),glow])
    geo=np.zeros(len(li)*3,dtype=VERT)
    select=li.ravel()
    verts=vi[select]
    positions=read(mesh.vertices,'co',3)
    if mesh.shape_keys:
        for i,key in enumerate(list(mesh.shape_keys.key_blocks)[1:]):
            delta=read(key.data,'co',3)-positions
            if mode=='body' and i in (2,3):continue
            slot=i-2 if mode=='body' and i>=4 else i
            assert 0<=slot<4,(o.name,key.name)
            assert np.max(abs(delta))<.99
            geo['morph'][:,3*slot:3*slot+3]=np.round(delta[verts]*32767).astype('<i2')
        if mode=='body':
            for key in list(mesh.shape_keys.key_blocks)[3:5]:
                positions+=(read(key.data,'co',3)-read(mesh.vertices,'co',3))*key.value
    geo['geo'][:,:3]=positions[verts]
    geo['geo'][:,3:6]=read(mesh.corner_normals,'vector',3)[select]
    if mesh.uv_layers:geo['geo'][:,6:8]=read(mesh.uv_layers.active.uv,'vector',2)[select]
    geo['color']=np.clip(np.rint(np.array(colors)[ids.repeat(3)]*255),0,255)
    geo['params']=np.clip(np.rint(np.array(params)[ids.repeat(3)]*255),0,255)
    geo['weight']=weights[verts];geo['bone']=bones[verts]
    return geo


def group(parts,names,mode):
    """以整套衣装、兵器或露肤组为单位合批。"""
    batches={}
    for o in parts:
        key='fixed'
        if mode=='body':key='skin'
        elif mode=='weapon' and o.data.shape_keys:key='sway'
        elif o.data.shape_keys:key='cape' if '披风' in o.name else 'right' if 'Right' in o.name else 'left'
        batches.setdefault(key,[]).append(mesh_data(o,names,mode))
    payload=[]
    for chan,draw in batches.items():
        raw=np.concatenate(draw)
        _,keep,indices=np.unique(raw.view('V72'),return_index=True,return_inverse=True)
        payload.append(dict(channel=chan,n=len(keep),data=bin64(raw[keep].tobytes()+indices.astype('<u4').tobytes())))
    out=dict(parts=payload)
    if mode!='cloth':
        image=texture(parts[0].data.materials[0])
        if image:
            data=image.packed_file.data
            fmt='png' if data.startswith(b'\x89PNG') else 'jpeg'
            out['tex']='data:image/'+fmt+';base64,'+base64.b64encode(data).decode('ascii')
    return out


def transforms(sc,rig,body,names):
    """记录 709 帧精确的 25 骨与握柄刚体。四个形变组随原时间推进。"""
    objects=[o for o in sc.objects if o.get('look_id')==2 and o.data.shape_keys]
    order=[body]+[next(o for o in objects if key in o.name)for key in ('Right','Left','披风')]
    grip=next(o for o in sc.objects if o.parent_bone=='WeaponSocket_R')
    inverse=[rig.data.bones[n].matrix_local.inverted()for n in names]
    frames=[]
    for t in range(1,sc.frame_end+1):
        sc.frame_set(t)
        row=[]
        mats=[rig.pose.bones[n].matrix@inv for n,inv in zip(names,inverse)]+[grip.matrix_world]
        for mat in mats:
            q=mat.to_quaternion().normalized()
            dual=Quaternion((0,*mat.translation))@q
            row.extend((q.x,q.y,q.z,q.w))
            row.extend((dual.x*.5,dual.y*.5,dual.z*.5,dual.w*.5))
        for ob in order:
            vals=[k.value for k in list(ob.data.shape_keys.key_blocks)[1:]]
            if ob==body:vals=[*vals[:2],*vals[4:]]
            row.extend((vals+[0]*4)[:4])
        frames.append(row)
    return bin64(np.asarray(frames,dtype='<f4').tobytes())


def pack():
    """只从复开的传入文件导出，浏览器无需文件服务器或网络。"""
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    body,=[o for o in sc.objects if o.name.startswith('Motion06  |')]
    names=rig.data.bones.keys()
    plan=records()
    result=dict(clips=json.loads(sc['clips']),dress=[],weapons=[],skin=[],pairs=SUITED)
    for i,name in enumerate(DRESS):
        rig['Outfit']=i;rig.update_tag();sc.frame_set(1)
        if i<3:result['skin'].append(group([body],names,'body'))
        obs=[o for o in sc.objects if o.get('look_id')==i]
        rec=group(obs,names,'cloth')
        rec.update(name=name,id=plan[name]['id'],tier=plan[name]['tier'],role=plan[name]['class'],
                   mask=0 if i in (0,14) else 1 if i in (1,3,4,5,6,7,8,9) else 2)
        result['dress'].append(rec)
        print('PACK',name,len(obs),flush=True)
    for i,name in enumerate(ARMS):
        obs=[o for o in sc.objects if o.get('arm_id')==i+1]
        rec=group(obs,names,'weapon')
        rec.update(name=name,id=plan[name]['id'],kind=GROUPS[i])
        result['weapons'].append(rec)
    rig['Outfit']=2;rig['Weapon']=1;rig.update_tag();sc.frame_set(1)
    result['pose']=transforms(sc,rig,body,names)
    path=Path(sys.argv[sys.argv.index('--')+1])
    path.write_text('const ARMORY='+json.dumps(result,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
    print('PACKED',path,path.stat().st_size)


def ritual_update(path):
    """只导出施法差量，其他动作和装备沿用验收用 v02 数据。"""
    import instruments
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    body,=[o for o in sc.objects if o.name.startswith('Motion06  |')]
    names=rig.data.bones.keys()
    extra=dict(weapons=[],skin=[],swing=[])
    for i in range(3):
        rig['Outfit']=i;rig.update_tag();sc.frame_set(1)
        extra['skin'].append(group([body],names,'body'))
    for j,title in enumerate(instruments.NAMES):
        obj,=[o for o in sc.objects if o.get('arm_id')==j+19]
        assert obj.name==title
        data=group([obj],names,'weapon')
        data.update(name=title,id=obj['item_id'],kind='道士法器',category=instruments.TYPES[j])
        extra['weapons'].append(data)
    rig['Outfit']=2;rig['Weapon']=22;rig.update_tag()
    extra['pose']=transforms(sc,rig,body,names)
    fan=next(o for o in sc.objects if o.get('arm_id')==22)
    for t in range(1,sc.frame_end+1):
        sc.frame_set(t)
        extra['swing'].extend([round(key.value,6) for key in list(fan.data.shape_keys.key_blocks)[1:]]+[0,0])
    path.write_text('const RITUAL='+json.dumps(extra,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf8')
    print('RITUAL',path,path.stat().st_size)


if __name__=='__main__':
    flags=sys.argv[sys.argv.index('--')+1:]
    if '--ritual' in flags:ritual_update(Path(flags[0]))
    else:pack()
