import bpy,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((HERE.parent/'javelin_grip_r104/manifest.json').read_text());rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
rows={}
for n in ('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'):
    o=bpy.data.objects[n];rings={}
    for v in o.data.vertices:rings.setdefault(round(v.co.z,5),[]).append(list(v.co))
    rows[n]={'materials':[s.name for s in o.data.materials],'rings':{str(z):{'count':len(vs),'mean':[sum(v[j] for v in vs)/len(vs) for j in range(3)],'width':[max(v[j] for v in vs)-min(v[j] for v in vs) for j in range(3)]} for z,vs in rings.items()},'polygons_by_material':{str(i):sum(p.material_index==i for p in o.data.polygons) for i in range(len(o.data.materials))}}
(HERE/'shaft_inventory.json').write_text(json.dumps(rows,indent=2)+'\n');print('## R105 shaft materials and axial rings measured',flush=True)
