from pathlib import Path
import bpy,json
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'Preview'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/Blender/Stage23C2_Equipment.blend'))
def use_scene(scene):bpy.context.window.scene=scene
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


sc=bpy.context.scene
m=json.loads((ROOT/'Manifest/equipment.json').read_text())
for i,r in enumerate(m['assets']):
 obj=bpy.data.objects[Path(r['model']).stem]
 for o in sc.objects:
  if o.type=='MESH':o.hide_render=o!=obj;o.hide_viewport=o!=obj
 lo=r['visualBoundsXYZ']['min'];hi=r['visualBoundsXYZ']['max'];ctr=[(lo[0]+hi[0])/2,(lo[2]+hi[2])/2,(lo[1]+hi[1])/2];scale=max(b-a for a,b in zip(lo,hi))*1.28
 render(sc,f'{i:02d}_iso.png',(3,8,2.1),ctr,scale,(420,530),True)
