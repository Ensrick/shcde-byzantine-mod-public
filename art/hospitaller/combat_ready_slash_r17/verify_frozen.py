"""Reopen frozen garments and verify raw samples plus the real driver clock."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    record=json.loads(a.source.with_name('bake.json').read_text())
    assert sha(a.source)==record['candidate_sha256']
    raw_path=a.source.with_name('native_cloth.npz')
    assert sha(raw_path)==record['raw_samples_sha256']
    raw=np.load(raw_path)
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    enabled=[(o.name,m.name) for o in bpy.context.scene.objects for m in o.modifiers
        if m.type in ('CLOTH','COLLISION') and (m.show_render or m.show_viewport)]
    assert not enabled
    rows=[]
    for garment in record['garments']:
        live=bpy.data.objects[garment['object']]
        cloth=next(m for m in live.modifiers if m.type=='CLOTH')
        settings=dict(quality=cloth.settings.quality,pin_stiffness=cloth.settings.pin_stiffness,
            collision_quality=cloth.collision_settings.collision_quality,
            distance_min=cloth.collision_settings.distance_min,
            self_distance_min=cloth.collision_settings.self_distance_min,
            vertex_group_mass=cloth.settings.vertex_group_mass,
            collider_collection=cloth.collision_settings.collection.name,
            effector_collection=cloth.settings.effector_weights.collection.name)
        expected_quality=12 if 'simulation_mesh' in garment else 20
        assert settings['quality']==expected_quality and settings['collision_quality']==12
        obj=bpy.data.objects[garment['display']]
        obj.hide_viewport=False
        obj.hide_set(False)
        keys=obj.data.shape_keys
        assert not keys.use_relative and len(keys.key_blocks)==len(raw[garment['role']])+1
        for index,coords in enumerate(raw[garment['role']],1):
            key=keys.key_blocks[f'Native {index:04d}']
            stored=np.empty(coords.size,np.float32)
            key.data.foreach_get('co',stored)
            assert np.array_equal(stored.reshape(coords.shape),coords)
            assert key.interpolation=='KEY_LINEAR'
            assert abs(key.frame-index*10)<.01
        # Only the frozen vertex stage is compared; post-surface modifiers are
        # excluded here and remain separately visible in the native render.
        for m in obj.modifiers:
            m.show_viewport=False
        error=0
        for f in (121,141.5,161,221.5,241,255.5,281,301):
            frame(f)
            expected_time=float(np.interp(f,np.arange(1,record['end']+1),
                [keys.key_blocks[f'Native {i:04d}'].frame for i in range(1,record['end']+1)]))
            assert abs(keys.eval_time-expected_time)<.0003
            ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh=ev.to_mesh()
            coords=np.empty(len(mesh.vertices)*3,np.float32)
            mesh.vertices.foreach_get('co',coords)
            ev.to_mesh_clear()
            lo,hi=math.floor(f)-1,math.ceil(f)-1
            expected=raw[garment['role']][lo]*(1-f%1)+raw[garment['role']][hi]*(f%1)
            error=max(error,float(np.max(np.abs(coords.reshape(expected.shape)-expected))))
        assert error<1e-5, (garment['role'],error)
        rows.append(dict(role=garment['role'],raw_keys_exact=len(raw[garment['role']]),
            clock_samples=8,maximum_local_interpolation_error=error,
            actual_saved_native_settings=settings,
            clock_kind=record.get('frozen_time_clock',{}).get('kind','unrepaired'),
            guard_recovery_local_delta=float(np.linalg.norm(raw[garment['role']][280]-raw[garment['role']][220],axis=1).max())))
    dump(a.out,dict(candidate_sha256=sha(a.source),raw_sha256=sha(raw_path),garments=rows,
        final_live_physics=enabled,scope='Actual frozen coordinates and half-frame clock; not garment collision or author approval.'))
    print('FROZEN RAW AND CLOCK VERIFIED',rows,flush=True)


if __name__=='__main__':
    main()
