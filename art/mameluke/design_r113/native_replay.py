"""Replay selected saved R113 setup: -- NATIVE.blend INDEX saber|lance.

Exact sampled pose only. Cache fallback also supports the archive's deps folder.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fitted import *
args=sys.argv[sys.argv.index('--')+1:];assert len(args)==3
path=Path(args[0]);index=int(args[1]);weapon=args[2];assert weapon in ['saber','lance']
selected=json.loads((H/'CURRENT_REVIEW.json').read_text());entry=next(r for r in selected['native_setups'] if Path(r['scene']).name==path.name);assert old.sha(path)==entry['sha256'];bpy.ops.wm.open_mainfile(filepath=str(path))
p=json.loads(bpy.context.scene['Mameluke_R112_Setup']);new=json.loads(bpy.context.scene['Mameluke_R113_Setup']);x={k:bpy.data.objects[p[k]] for k in ['rig','bow','string','arrow','lance']};x['old_lance']=bpy.data.objects[new['old_pole']];x['new_lance']=bpy.data.objects[new['pole']];x['support']=[bpy.data.objects[n] for n in new['support']];x['gear']=[bpy.data.objects[n] for n in p['gear']];x['neck_offset']=p['neck_offset']
def cache(record):
    file=Path(record['cache']);candidates=[file,path.parent/file.name,path.parent.parent/file.name,path.parent/'deps'/file.name,path.parent.parent/'deps'/file.name]
    file=next((f for f in candidates if f.exists()),file);expected=record.get('cache_sha256',record.get('sha256'));assert old.sha(file)==expected
    with np.load(file) as z:return {k:z[k] for k in z.files}
data=cache(p['cache']);br=cache(new['border_rider_source']);x['carry_offset']=np.array(entry['fitted_offset_world_m'])
points=br['sling'];centers=points.reshape(len(points),-1,6,3).mean(2);g=br['guide'];axis=g[:,1]-g[:,0];axis/=np.linalg.norm(axis,axis=1)[:,None];v=centers-g[:,None,0];distance=np.linalg.norm(v-np.sum(v*axis[:,None,:],axis=2)[:,:,None]*axis[:,None,:],axis=2);weights=np.clip(1-distance/.18,0,1);weights=weights*weights*(3-2*weights);x['sling_displacement']=np.repeat(weights,6,axis=1)[:,:,None]*x['carry_offset'][None,None,:]
check=apply(x,data,br,list(data['indices']).index(index),weapon);print(json.dumps({'scene':str(path),'source_index':index,'loadout':weapon,'checks':check,'scope':'Exact cache sample on the actual saved native; no save, interpolation, export or game.'}))
