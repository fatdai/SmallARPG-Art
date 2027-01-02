# 生成网格，再根据完整的包围尺寸计算相机的取景范围。
finish()
points=np.vstack([v for _,v,*_ in geo])
dims=np.ptp(points,axis=0)
print(NAME,'XYZ',dims,'TRIS',sum(len(o.data.loop_triangles) for o in parts.objects))
assert abs(dims[2]-L)<.00005,(NAME,dims[2])
if WIDTH and KEY!=7:assert abs(dims[0]-WIDTH)<.00005,(NAME,dims[0])
mid=(points[:,2].max()+points[:,2].min())/2

# 用柔光箱控制剑脊的反光，两侧窄条灯单独勾勒真实开锋。
def area(name,loc,aim,size,length,power,color,roll=0):
    scale_light=L/.9625
    loc=Vector(loc)*scale_light
    aim=Vector(aim)*scale_light
    data=bpy.data.lights.new(name,'AREA')
    data.shape='RECTANGLE'
    data.size=size*scale_light
    data.size_y=length*scale_light
    data.energy=power*scale_light**2
    data.color=color
    ob=bpy.data.objects.new(name,data)
    studio.objects.link(ob)
    ob.location=loc
    ob.rotation_mode='QUATERNION'
    ob.rotation_quaternion=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y') @ Quaternion((0,0,1),radians(roll))
    ob.hide_set(True)


area("Key | satin",(-.47,-1.32,.54),(0,0,.4),.43,1.42,9.2,(1,.98,.936),-9)
area("Blade | left",(-1.1,-.73,.45),(0,0,.32),.12,1.72,3.3,(.90,.949,1))
area("Blade | right",(1.12,-.68,.44),(0,0,.36),.12,1.60,3.5,(.85,.94,1))
area("Sky | upper left",(-.65,.12,1.16),(0,0,.18),.8,1.4,8,(1,.944,.875))
area("Fill | cold",(1.15,-1.38,.78),(0,0,.2),.80,1.86,.95,(.74,.845,1.0))
area("Rim | back",(.35,.89,.24),(0,0,.18),.28,1.82,6.8,(.82,.90,1))
area("Base | lower left",(-.59,-.23,-.75),(0,0,0),.65,.46,.78,(.95,.97,1.0))
area("Guard | silver edge",(.43,.33,1.56),(0,0,.11),.34,.95,5.4,(.96,.987,1))
area("Guard | reverse",(-.57,-.73,-.52),(0,0,.05),.4,.55,1.75,(.84,.925,1))
area("Polish | edge",(-1.32,-.38,.38),(0,0,.39),.135,1.37,4.9,(.90,.96,1))
area("Steel | narrow",(-.14,-1.41,.6),(0,0,.36),.035,1.8,1,(1,.99,.98))
area("Metal | broad",(.32,-1.66,.45),(0,0,.49),.67,1.75,2,(.8,.91,1))
area("Scroll | high",(.45,-.33,1.38),(0,0,.58),.74,.68,3.4,(1,.91,.79))
# 摄影棚环境使用相机独立的深灰背景，以免底色影响钢材反射。
world = bpy.data.worlds.new('Slate  |  Soft horizon')
scene.world=world
wn=world.node_tree.nodes
link=world.node_tree.links.new
env=wn.get("Background")
env.inputs['Color'].default_value=(.115,.134,.163,1)
env.inputs['Strength'].default_value=.43
env.location=(0,280)
path=wn.new("ShaderNodeLightPath")
path.location=(-235,600)
coords=wn.new('ShaderNodeTexCoord')
coords.location=(-780,-60)
distance=wn.new('ShaderNodeVectorMath')
distance.operation='DISTANCE'
distance.inputs[1].default_value=(.40,.52,0)
distance.location=(-555,-60)
link(coords.outputs['Window'],distance.inputs[0])
shades=wn.new('ShaderNodeValToRGB')
shades.location=(-340,-60)
shades.color_ramp.elements[0].color=(.108,.125,.155,1)
shades.color_ramp.elements[1].color=(.008,.012,.019,1)
shades.color_ramp.elements[1].position=.75
link(distance.outputs['Value'],shades.inputs[0])
bg=wn.new("ShaderNodeBackground")
bg.location=(0,10)
link(shades.outputs['Color'],bg.inputs[0])
mix=wn.new("ShaderNodeMixShader")
mix.location=(240,220)
link(path.outputs['Is Camera Ray'],mix.inputs[0])
link(env.outputs[0],mix.inputs[1])
link(bg.outputs[0],mix.inputs[2])
wn.get('World Output').location=(480,220)
link(mix.outputs[0],wn.get('World Output').inputs['Surface'])


# 以摄影机投影后的边界留出画框。细节镜头锁定到原画识别部位。
def camera(name,yaw,pitch,roll,aspect,detail=None,fit=.875):
    data=bpy.data.cameras.new(name)
    data.type='ORTHO'
    data.clip_start=.005
    data.clip_end=20
    cam=bpy.data.objects.new(name,data)
    studio.objects.link(cam)
    a,e=radians(yaw),radians(pitch)
    direction=Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    cam.rotation_mode='QUATERNION'
    rot=(-direction).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(roll))
    cam.rotation_quaternion=rot
    if detail:
        x,y,width=detail
        focus=Vector(((x-ox)*sx,0,(oy-y)*sz))
        span=width*sz
    else:
        pos=points@np.array(rot.to_matrix())
        focus=rot@Vector((pos.max(0)+pos.min(0))/2)
        extent=np.ptp(pos,0)
        span=max(extent[0]*max(1,1/aspect),extent[1]*max(1,aspect))/fit
    data.ortho_scale=span
    cam.location=focus+direction*4
    cam.hide_set(True)
    return cam

front=camera('02  Front',0,0,0,2/3,fit=.89)
sidecam=camera('03  Side',90,0,0,.48,fit=.89)
hero=camera('01  Studio',22 if KEY!=5 else 28,-12,60,1.5)
detail=camera('04  Signature',-16,12,8,4/3,FOCUS)
handle=camera('05  Grip',23,-10,62,1.5,GRIPDETAIL)
spin=camera('06  Turntable',0,0,0,2/3,(ox,(top+bot)*.5,(bot-top)/.89))
scene.render.engine='CYCLES'
scene.cycles.samples=96
scene.cycles.use_denoising=True
scene.cycles.preview_samples=24
scene.cycles.max_bounces=3
scene.cycles.sample_clamp_indirect=3.
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_percentage=100
scene.render.filter_size=1.1
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.camera=hero
scene.render.resolution_x=2160
scene.render.resolution_y=1440
scene.render.filepath='//Studio.png'
for obj in parts.objects:obj.select_set(True)
bpy.context.view_layer.objects.active=parts.objects[0]
bpy.context.view_layer.update()
for area_ui in bpy.context.screen.areas:
    if area_ui.type=='VIEW_3D':
        viewport=area_ui.spaces.active
        viewport.overlay.show_overlays=False
        viewport.clip_start=.001
        viewport.clip_end=50
        viewport.shading.type='MATERIAL'
        viewport.shading.studio_light='studio.exr'
        viewport.shading.studiolight_background_alpha=0
        viewport.shading.studiolight_intensity=1.25
        view=viewport.region_3d
        view.view_perspective='ORTHO'
        view.view_location=hero.location+hero.rotation_quaternion@Vector((0,0,-4))
        view.view_rotation=hero.rotation_quaternion
        view.view_distance=hero.data.ortho_scale*1.02
script=bpy.data.texts.new('Source - Build.py')
script.write(Path(__file__).read_text(encoding='utf-8'))
bpy.ops.export_scene.gltf(filepath=str(out/(NAME+'.glb')),export_format='GLB',use_selection=True,
        export_animations=False,export_tangents=True,export_yup=True,export_extras=True,
        export_image_format='AUTO',export_cameras=False,export_lights=False)
for obj in parts.objects:obj.select_set(False)
bpy.ops.wm.save_as_mainfile(filepath=str(out/(NAME+'.blend')),compress=True,check_existing=False)

