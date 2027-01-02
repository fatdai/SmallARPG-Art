"""验证手和法器一起转动时，实体与身体、宽袍之间的实际网格接触。"""
import sys, bpy, numpy as np, json
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree as Tree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from check_ritual import points, xyz
from unity_armory import avoid

def audit():
    """对照同一握点，在逐帧修改的真实手骨和挂点下检测四道袍。"""
    s=bpy.context.scene
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    wrist=rig.pose.bones['RightHand']
    g=next(o for o in s.objects if o.parent_bone=='WeaponSocket_R')
    body=next(o for o in s.objects if o.name.startswith('Motion06  |'))
    d=bpy.context.evaluated_depsgraph_get()
    report={}
    for n,frames in [(25,[*range(243,295),*range(316,432)]),(20,range(295,316)),(26,range(295,316))]:
        tool=next(o for o in s.objects if o.get('arm_id')==n)
        faces=[p.vertices[:]for p in tool.data.polygons if abs(p.center.z)>.065 or np.linalg.norm(p.center[:2])>.022]
        errors={};minimum=10.;count=0;delta=0
        for k in range(14,18):
            rig['Outfit']=k;rig['Weapon']=n;rig.update_tag()
            parts=[body]+[o for o in s.objects if o.get('look_id')==k]
            for t in frames:
                s.frame_set(t)
                center,q=avoid(rig,g,t)
                turn=Matrix.Translation(center)@q.to_matrix().to_4x4()@Matrix.Translation(-center)
                wanted=turn@g.matrix_world
                wrist.matrix=turn@wrist.matrix
                d.update()
                delta=max(delta,float(np.max(abs(np.array(wanted)-np.array(g.matrix_world)))))
                v=points(tool,np.array(g.matrix_world))
                minimum=min(minimum,float(v[:,2].min()))
                a,b=v.min(0),v.max(0)
                item=Tree.FromPolygons(v.tolist(),faces,all_triangles=True)
                for part in parts:
                    w=xyz(part.evaluated_get(d).data)
                    if np.any(a>w.max(0)) or np.any(b<w.min(0)):continue
                    if item.overlap(Tree.FromObject(part,d)):errors.setdefault(str(k)+'/'+part.name,[]).append(t)
                count+=1
        report[tool.name]=dict(tests=count,low_mm=round(minimum*1000,3),error_mm=delta*1000,overlap=errors)
        print(tool.name,count,round(minimum,4),delta,str(errors)[:280],flush=True)
    return report


if __name__=='__main__':
    Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(audit(),ensure_ascii=False,indent=2),encoding='utf8')
