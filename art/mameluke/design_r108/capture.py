from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bank import *
rows={}
for kind in ['relaxed','attentive','look','lance_relaxed','lance_attentive']:
    z=opened(kind);r=bpy.data.objects.get(a.ACTOR) or bpy.data.objects['Shared_Humanoid_CC0_Rig'];h=bpy.data.objects[a.HORSE]
    names=list(r.pose.bones);hn=list(h.pose.bones);end=bpy.context.scene.frame_end
    phases=np.arange(1,end+.1,.5)
    data={k:[] for k in ['basis','posed','actor_world','horse_basis','horse_posed','horse_world','horse_surface','sword_world','shield_world','lance_world']}
    a.frame(1)
    mounts={n:matrix((r.matrix_world@r.pose.bones[b].matrix).inverted()@bpy.data.objects[n].matrix_world) for n,b in [(LANCE,'hand_r'),(a.SWORD,'pelvis' if kind.startswith('lance') else 'hand_r'),(a.SHIELD,'lowerarm_l')]}
    for p in phases:
        a.frame(float(p))
        for key,v in [('basis',[b.matrix_basis for b in names]),('posed',[b.matrix for b in names]),('actor_world',r.matrix_world),('horse_basis',[b.matrix_basis for b in hn]),('horse_posed',[b.matrix for b in hn]),('horse_world',h.matrix_world),('horse_surface',a.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])),('sword_world',bpy.data.objects[a.SWORD].matrix_world),('shield_world',bpy.data.objects[a.SHIELD].matrix_world),('lance_world',bpy.data.objects[LANCE].matrix_world)]:data[key].append(np.array(v))
    path=O/(kind+'_source.npz');assert not path.exists()
    np.savez_compressed(path,phases=phases,names=np.array([b.name for b in names]),horse_names=np.array([b.name for b in hn]),lance_raw=np.array([v.co[:] for v in bpy.data.objects[LANCE].data.vertices]),**{k:np.array(v) for k,v in data.items()})
    row={'source':z['scene'],'source_sha256':z['scene_sha256'],'cache':str(path),'cache_sha256':a.g.sha(path),'end':end,'samples':len(phases),'mounts':mounts,'actions':{n:bpy.data.objects[n].animation_data.action.name for n in [r.name,a.HORSE,a.SWORD,a.SHIELD] if bpy.data.objects[n].animation_data and bpy.data.objects[n].animation_data.action},'actor':r.name,'rest':a.g.rest(r)}
    rows[kind]=row;print('## captured complete source',kind,len(phases),flush=True)
write('capture_receipt.json',rows)
