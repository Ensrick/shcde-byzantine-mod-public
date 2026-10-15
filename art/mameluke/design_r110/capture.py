from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
rows={};display=read('design_r84/scene_receipt.json')['displayed_horse_surfaces'];meta=json.loads(ASSEMBLY.read_text())
roles=[n for n in meta if n.startswith(('Cataphract_R','Kenchoo_','R50_Physics_','R51c_Rehung_')) or n=='Mameluke_R52_Surface_Anchored_Tail_Trim']
for key,z in SOURCES.items():
    assert sha(z['scene'])==z['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene']);a.frame(1)
    r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];h=bpy.data.objects[a.HORSE];names=list(r.pose.bones.keys());phases=np.arange(1,33.01,.5)
    source_map={};geometry={}
    for n in display:
        ob=bpy.data.objects[n];role='Mameluke_R56_Saddle_Rear_Coverage_Underlap' if n=='Mameluke_R56_Saddle_Rear_Coverage_Underlap' else None
        if role is None:
            candidates=[p for p in roles if ('Mameluke_R75_Gallop_'+p)[:63]==n]
            assert len(candidates)==1,(n,candidates);role=candidates[0]
        source_map[n]={'original_role':role,'materials':[s.material.name if s.material else None for s in ob.material_slots],'slots':len(ob.material_slots),'vertices':len(ob.data.vertices),'parent':ob.parent.name if ob.parent else None,'modifiers':[(m.name,m.type) for m in ob.modifiers]};geometry[n]=[]
    data={k:[] for k in ['basis','actor_world','horse_basis','horse_world','seat']}
    mounts={n:mat((r.matrix_world@r.pose.bones[b].matrix).inverted()@bpy.data.objects[n].matrix_world) for n,b in [(LANCE,'hand_r'),(a.SWORD,'hand_r' if key=='saber' else 'pelvis'),(a.SHIELD,'lowerarm_l')]}
    for f in phases:
        a.frame(float(f))
        for k,v in [('basis',[r.pose.bones[n].matrix_basis for n in names]),('actor_world',r.matrix_world),('horse_basis',[b.matrix_basis for b in h.pose.bones]),('horse_world',h.matrix_world),('seat',h.matrix_world@h.pose.bones['Torso2'].matrix)]:data[k].append(np.array(v))
        for n in display:geometry[n].append(a.surface(bpy.data.objects[n]))
    path=O/(key+'_source.npz');assert not path.exists();np.savez_compressed(path,phases=phases,names=np.array(names),**{k:np.array(v) for k,v in data.items()},**{'horse_display_'+str(i):np.array(geometry[n]) for i,n in enumerate(display)})
    changing={n:float(np.max(np.abs(np.array(data['basis'])[:,j]-np.array(data['basis'])[0,j]))) for j,n in enumerate(names)};changing={n:v for n,v in changing.items() if v>2e-5}
    rows[key]={'scene':z['scene'],'sha256':z['scene_sha256'],'cache':str(path),'cache_sha256':sha(path),'rest':a.g.rest(r),'horse_rest':a.g.rest(h),'display':source_map,'display_order':display,'mounts':mounts,'moving_bones':changing,'samples':65}
    print('## captured approved complete gallop',key,'moving',changing,'horse surfaces',len(display),flush=True)
write('capture_receipt.json',rows)
# Read-only current-appearance routing inventory, separate from donor material names.
inventory={}
for style,z in BANKS.items():
    assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene']);a.frame(1)
    inventory[style]={n:{'exists':n in bpy.data.objects,'materials':[s.material.name if s.material else None for s in bpy.data.objects[n].material_slots] if n in bpy.data.objects else []} for n in roles+['Mameluke_R56_Saddle_Rear_Coverage_Underlap']}
write('appearance_routing_inventory.json',inventory)
