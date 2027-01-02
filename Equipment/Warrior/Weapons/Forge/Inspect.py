"""读取铁剑工程与当前 Blender 的 API，不写出铁剑文件。"""
import bpy as b,mathutils,inspect,bmesh
d=b.data
s=b.context.scene
for o in s.objects:
    if o.type=='MESH':
        o.data.calc_loop_triangles()
        print(o.name,tuple(o.location),tuple(o.dimensions),len(o.data.loop_triangles),o.data.uv_layers.active.name)
    if o.type=='LIGHT':
        print(o.name,o.data.type,tuple(round(x,3) for x in o.location),o.data.energy,o.data.size,o.data.size_y)
    if o.type=='CAMERA':
        print(o.name,o.data.type,o.data.ortho_scale)
print([(i.name,i.size[:],i.colorspace_settings.name,bool(i.packed_file)) for i in d.images])
print([(m.name,[(l.from_node.type,l.to_socket.name) for l in m.node_tree.links]) for m in d.materials if m.node_tree])
for t in d.texts:
    print(t.name,len(t.as_string()))
    print('\n'.join(line for line in t.as_string().splitlines() if line.startswith(('def ','#','import ','scene.','BLADE','GRIP','L ','HERO'))))
print(b.ops.import_scene.gltf.__doc__[:490])
print(b.ops.wm.save_as_mainfile.__doc__[:720])
print(b.ops.render.render.__doc__,b.ops.wm.read_factory_settings.__doc__)
print(b.context.preferences.addons['cycles'].preferences.get_device_types(b.context))
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.refresh_devices()
print([(x.name,x.type) for x in p.devices])
print('World',s.world.name)
print('Normals',o.type, [x for x in dir(d.meshes[0]) if 'normal' in x or 'tangent' in x])
print(bmesh.ops.bevel.__doc__[:1000])
print([s for s in dir(mathutils.geometry) if 'delaunay' in s or 'tessellate' in s])
print(mathutils.geometry.delaunay_2d_cdt.__doc__[:1950])
print(d.images.new.__doc__,d.images[0].pack.__doc__,d.meshes[0].set_sharp_from_angle.__doc__)
print([p.name for p in d.materials[0].node_tree.nodes.get('Principled BSDF').inputs])

