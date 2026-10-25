"""Locate the preserved A failure in actual weighted garment triangles."""
import bpy,sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from geometry import surface,tree
x=json.loads((S/'manifest.json').read_text());out={}
for label,p in [('guard',GUARD),('candidate',Path(x['candidate']))]:
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];o=bpy.data.objects['Varangian_Armour_Torso'];g=surface(o,True)
    result=dict(rest={n:[list(v) for v in rig.data.bones[n].matrix_local] for n in ['lowerarm_l','hand_l','upperarm_l']},keys=[dict(name=k.name,value=k.value,maximum_delta=float(max((v.co-o.data.shape_keys.key_blocks[0].data[i].co).length for i,v in enumerate(k.data)))) for k in o.data.shape_keys.key_blocks if k.name=='Basis' or 'Walk' not in k.name],parts={},hand_to_forearm=[list(v) for v in rig.pose.bones['lowerarm_l'].matrix.inverted()@rig.pose.bones['hand_l'].matrix])
    for n in x['hardware_mounts']:
        hw=surface(bpy.data.objects[n]);pairs=tree(hw).overlap(tree(g));groups={};points=[]
        for a,b in pairs:
            for i in g['t'][b]:
                w=g['w'][int(i)];d=max(w,key=w.get);groups[d]=groups.get(d,0)+1
                if len(points)<12:points.append(list(g['v'][int(i)]))
        result['parts'][n]=dict(pairs=len(pairs),dominant_garment_regions=groups,points=points,mount=[list(v) for v in (rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@bpy.data.objects[n].matrix_world])
    out[label]=result
record('support_diagnosis_a.json',out)
print('SUPPORT_DIAGNOSIS',json.dumps({k:dict(keys=v['keys'],parts={n:dict(pairs=q['pairs'],regions=q['dominant_garment_regions']) for n,q in v['parts'].items() if q['pairs']}) for k,v in out.items()}),flush=True)
