from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
rows={}
items=dict(SOURCES);items['neutral']={'scene':NEUTRAL['scene'],'sha256':NEUTRAL.get('scene_sha256',NEUTRAL.get('sha256')),'frames':0,'loadout':'saber'}
for key,z in items.items():
    assert sha(z['scene'])==z['sha256'],('Pinned source changed',key)
    bpy.ops.wm.open_mainfile(filepath=z['scene']);a.frame(1)
    r=bpy.data.objects.get(a.ACTOR) or bpy.data.objects['Shared_Humanoid_CC0_Rig'];h=bpy.data.objects[a.HORSE]
    names=list(r.pose.bones.keys());horse_names=list(h.pose.bones.keys())
    phases=np.arange(1,z['frames']+1.01,.5) if key!='neutral' else np.array([1.])
    mounts={n:mat((r.matrix_world@r.pose.bones[b].matrix).inverted()@bpy.data.objects[n].matrix_world) for n,b in [(a.SWORD,'hand_r' if z['loadout']=='saber' else 'pelvis'),(a.SHIELD,'lowerarm_l'),(LANCE,'hand_r')]}
    data={k:[] for k in ['basis','posed','actor_world','horse_basis','horse_world','horse_surface','seat','sword_world','shield_world','lance_world','patch_surface']}
    for f in phases:
        a.frame(float(f))
        for k,v in [('basis',[r.pose.bones[n].matrix_basis for n in names]),('posed',[r.pose.bones[n].matrix for n in names]),('actor_world',r.matrix_world),('horse_basis',[h.pose.bones[n].matrix_basis for n in horse_names]),('horse_world',h.matrix_world),('horse_surface',a.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])),('seat',h.matrix_world@h.pose.bones['Torso2'].matrix),('sword_world',bpy.data.objects[a.SWORD].matrix_world),('shield_world',bpy.data.objects[a.SHIELD].matrix_world),('lance_world',bpy.data.objects[LANCE].matrix_world),('patch_surface',a.surface(bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap']))]:data[k].append(np.array(v))
    path=O/(key+'_source.npz');assert not path.exists()
    np.savez_compressed(path,phases=phases,names=np.array(names),horse_names=np.array(horse_names),**{k:np.array(v) for k,v in data.items()})
    moving={n:float(np.max(np.abs(np.array(data['basis'])[:,j]-np.array(data['basis'])[0,j]))) for j,n in enumerate(names)};moving={n:v for n,v in moving.items() if v>2e-5}
    mount_errors={}
    for n,b,k in [(a.SWORD,'hand_r' if z['loadout']=='saber' else 'pelvis','sword_world'),(a.SHIELD,'lowerarm_l','shield_world'),(LANCE,'hand_r','lance_world')]:
        j=names.index(b);mount_errors[n]=max(a.err((Matrix(data['actor_world'][i])@Matrix(data['posed'][i][j])).inverted()@Matrix(data[k][i]),mounts[n]) for i in range(len(phases)))
    rows[key]={**z,'cache':str(path),'cache_sha256':sha(path),'samples':len(phases),'rest':a.g.rest(r),'horse_rest':a.g.rest(h),'mounts':mounts,'mount_variation':mount_errors,'moving_bones':moving,'actor_world_motion':a.err(np.array(data['actor_world']),np.array(data['actor_world'])[0]),'horse_surface_motion_m':a.err(np.array(data['horse_surface']),np.array(data['horse_surface'])[0]),'source_actor':r.name,'visible':{o.name:{'material':[s.material.name if s.material else None for s in o.material_slots],'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'modifiers':[(m.name,m.type) for m in o.modifiers]} for o in bpy.context.scene.objects if o.type in ['MESH','CURVE'] and not o.hide_render}}
    print('## source capture',key,'samples',len(phases),'moving',moving,'mounts',mount_errors,flush=True)
write('capture_receipt.json',rows)
