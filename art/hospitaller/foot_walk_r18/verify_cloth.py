"""Exact native coordinates and saved absolute-key clock for the walk bank."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
r=json.loads(a.source.with_name('bake.json').read_text())
assert sha(a.source)==r['candidate_sha256']
raw_path=a.source.with_name('native_cloth.npz')
assert sha(raw_path)==r['raw_samples_sha256']
raw=np.load(raw_path)
bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
enabled=[(o.name,m.name) for o in bpy.context.scene.objects for m in o.modifiers
         if m.type in ('CLOTH','COLLISION') and (m.show_render or m.show_viewport)]
assert not enabled
results=[]
for g in r['garments']:
    live=bpy.data.objects[g['object']]
    cloth=next(m for m in live.modifiers if m.type=='CLOTH')
    assert cloth.settings.quality==10 and cloth.collision_settings.collision_quality==8
    assert not cloth.point_cache.use_disk_cache
    obj=bpy.data.objects[g['display']]
    obj.hide_viewport=False
    obj.hide_set(False)
    keys=obj.data.shape_keys
    assert not keys.use_relative and len(keys.key_blocks)==r['end']+1
    assert not keys.animation_data.drivers and keys.animation_data.action
    for i,coords in enumerate(raw[g['role']],1):
        stored=np.empty(coords.size,np.float32)
        key=keys.key_blocks[f'Native {i:04d}']
        key.data.foreach_get('co',stored)
        assert np.array_equal(stored.reshape(coords.shape),coords)
        assert key.interpolation=='KEY_LINEAR'
    for mod in obj.modifiers:
        mod.show_viewport=False
    maximum=0
    phases=(121,121.5,141,160.5,161,181.5,201,221.5,241)
    for f in phases:
        frame(f)
        time=np.interp(f,np.arange(1,r['end']+1),
                       [keys.key_blocks[f'Native {i:04d}'].frame for i in range(1,r['end']+1)])
        assert abs(keys.eval_time-time)<.0003
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=ev.to_mesh()
        stored=np.empty(len(mesh.vertices)*3,np.float32)
        mesh.vertices.foreach_get('co',stored)
        ev.to_mesh_clear()
        lo,hi=math.floor(f)-1,math.ceil(f)-1
        wanted=raw[g['role']][lo]*(1-f%1)+raw[g['role']][hi]*(f%1)
        maximum=max(maximum,float(np.max(np.abs(stored.reshape(wanted.shape)-wanted))))
    assert maximum<1e-5
    results.append(dict(role=g['role'],raw_keys_exact=r['end'],clock_samples=len(phases),
        maximum_local_interpolation_error=maximum,
        cycle_seam_local_delta={str(f):float(np.linalg.norm(raw[g['role']][f+39]-raw[g['role']][f-1],axis=1).max())
                               for f in (121,161,201)},
        quality=cloth.settings.quality,collision_quality=cloth.collision_settings.collision_quality))
dump(a.out,dict(candidate_sha256=sha(a.source),raw_sha256=sha(raw_path),garments=results,
    final_live_physics=enabled,scope='Native cache and exact saved playback only; not garment contact or clinical physics.'))
print('R18 EXACT FREEZE VERIFIED',results,flush=True)
