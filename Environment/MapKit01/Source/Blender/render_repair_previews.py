"""Re-render changed pine and assembly from the actual v0.2 editable source."""
from pathlib import Path
import bpy, math
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];P=ROOT/'Preview'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Source/Blender/MapKit01.blend'))
def use_scene(scene): bpy.context.window.scene=scene
def bounds(objs):
    vv=[o.matrix_world@v.co for o in objs for v in o.data.vertices]
    return ([min(v[i] for v in vv) for i in range(3)],[max(v[i] for v in vv) for i in range(3)])
# Identical rendering utility as reproducible main source build.
src=(ROOT/'Source/Blender/build_mapkit.py').read_text()
exec(src[src.index('def setup_render('):src.index('# Source save first')])
sc=bpy.data.scenes['SM_M01_Tree_Pine'];use_scene(sc);bpy.context.view_layer.update()
lo,hi=bounds([o for o in sc.objects if o.type=='MESH']);ctr=[(a+b)/2 for a,b in zip(lo,hi)];scale=max(b-a for a,b in zip(lo,hi))*1.42
render(sc,'05_iso.png',(4,-7,5),ctr,scale,(640,640),True)
for label,ang in [('front',(0,-1,0)),('side',(1,0,0)),('top',(0,0,1))]:
    render(sc,'05_'+label+'.png',ang,ctr,scale,(420,420),False)
assembly=bpy.data.scenes['Assembly_Grid_11x7']
# Ground plane + render uses same authored layout; add a second 1.75m pawn
# under canopy overhang as a scale / clearance reference (preview-only).
use_scene(assembly)
refmat=bpy.data.materials['Preview_Adventurer_Teal']
bpy.ops.mesh.primitive_cube_add(size=1,location=(7.8,-1,.65));o=bpy.context.object;o.name='CanopyClearancePawn_Body';o.scale=(.4,.29,1.3);o.data.materials.append(refmat)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.225,location=(7.8,-1,1.525));o=bpy.context.object;o.name='CanopyClearancePawn_Head';o.data.materials.append(refmat)
exec(src[src.index('# Assembly preview. Add supporting studio floor'):src.index("print('DONE ASSETS',len(records),flush=True)",src.index('# Assembly preview. Add supporting studio floor'))])
