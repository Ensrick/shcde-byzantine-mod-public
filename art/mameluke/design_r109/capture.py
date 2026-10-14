from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
rows={}
for key,z in SOURCES.items():
    opened(z);r=bpy.data.objects.get(a.ACTOR) or bpy.data.objects['Shared_Humanoid_CC0_Rig'];h=bpy.data.objects[a.HORSE]
    names=list(r.pose.bones.keys());phases=np.arange(1,33.01,.5) if key!='relaxed' else np.array([1.])
    out={k:[] for k in ['basis','posed','actor_world','horse_basis','horse_world','horse_surface','seat']}
    mounts={n:mat((r.matrix_world@r.pose.bones[b].matrix).inverted()@bpy.data.objects[n].matrix_world) for n,b in [(a.SWORD,'pelvis' if key=='lance' else 'hand_r'),(a.SHIELD,'lowerarm_l'),(LANCE,'hand_r')]}
    for f in phases:
        a.frame(float(f))
        for k,v in [('basis',[r.pose.bones[n].matrix_basis for n in names]),('posed',[r.pose.bones[n].matrix for n in names]),('actor_world',r.matrix_world),('horse_basis',[b.matrix_basis for b in h.pose.bones]),('horse_world',h.matrix_world),('horse_surface',a.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])),('seat',h.matrix_world@h.pose.bones['Torso2'].matrix)]:out[k].append(np.array(v))
    path=O/(key+'_source.npz');assert not path.exists();np.savez_compressed(path,phases=phases,names=np.array(names),**{k:np.array(v) for k,v in out.items()})
    rows[key]={'scene':z['scene'],'sha256':z['scene_sha256'],'cache':str(path),'cache_sha256':sha(path),'rest':a.g.rest(r),'mounts':mounts,'samples':len(phases),'horse_rest':a.g.rest(h)}
    print('## complete slow-ride source captured',key,len(phases),flush=True)
write('capture_receipt.json',rows)
