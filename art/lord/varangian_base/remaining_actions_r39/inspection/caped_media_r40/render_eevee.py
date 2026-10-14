"""Exact accepted scan lighting/cameras with audited fresh raw cloth replay."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from adapter import OLD, SCAN, c, load, actor_result, source_authorities

m = load('_r40_accepted_scan_renderer', SCAN/'render_eevee.py')
initialize_original = m.initialize
guard_original = m.guard


def initialize(spec):
    actor_result(spec); build, audit = source_authorities(spec)
    initialize_original(spec)
    cape = bpy.data.objects[spec['cape_object']]
    c.require(cape.parent is None and not cape.constraints and not cape.vertex_groups
              and np.array_equal(np.asarray(cape.matrix_world), np.eye(4)), 'Untransformed exact native cape required')
    c.require(not cape.hide_render and not cape.hide_viewport and cape.get('raw_native_cloth') is True,
              'Full visible genuine native cape required')
    c.require(cape.get('action_id')==build['action']['action_id'] and cape.get('team_colour_primary') is True,
              'Fresh action/team cape identity flags changed')
    c.require([mod.type for mod in cape.modifiers] == ['TRIANGULATE', 'SOLIDIFY'], 'Audited replay modifiers changed')
    c.require(abs(cape.modifiers[1].thickness-.002)<1e-9 and cape.modifiers[1].offset==0,
              'Audited complete2mm shell required')
    with np.load(spec['cape_raw_path'], allow_pickle=False) as data:
        raw = np.array(data['positions']); review = np.array(data['review_positions'])
        c.require(raw.shape == (406,1413,3) and review.shape == (286,1413,3)
                  and np.isfinite(raw).all() and np.array_equal(review,raw[120:406]), 'Full unfiltered fresh raw samples required')
        faces = np.array(data['faces'])
    c.require(np.array_equal(np.asarray([tuple(poly.vertices) for poly in cape.data.polygons]),faces), 'Original replay face order changed')
    keys = cape.data.shape_keys.key_blocks
    c.require(len(keys)==287 and keys[0].name=='Basis', 'Complete286phase raw shape replay required')
    for index,key in enumerate(keys):
        phase=max(0,index-1); coordinates=np.empty(1413*3,np.float32);key.data.foreach_get('co',coordinates)
        c.require(index==0 or key.name=='Native phase'+str(phase), 'Raw phase key identity changed')
        c.require(np.array_equal(coordinates.reshape(1413,3),review[phase].astype(np.float32)), 'Actual saved key differs from raw sample')
    m.m.RENDER_GUARDS.update(cape=cape,cape_review=review,cape_spec=spec,
                             raw_replay_scope='Actual saved raw key coordinates/value mix; evaluated complete shell separately fingerprinted and framed, no live cloth solve')
    guard()


def guard():
    checks=guard_original();g=m.m.RENDER_GUARDS
    if g and 'cape_review' in g:
        phase=float(bpy.context.scene.frame_current_final)
        c.require(phase.is_integer() and 0<=phase<=285, 'Unplanned cape capture phase')
        cape=g['cape'];keys=cape.data.shape_keys.key_blocks
        c.require(len([ob for ob in bpy.data.objects if ob.type=='MESH' and not ob.hide_render])==42,
                  'All42 current visible equipped surfaces must remain present')
        basis=np.empty(1413*3,np.float32);keys[0].data.foreach_get('co',basis)
        coordinates=basis.astype(np.float64)
        for key in keys[1:]:
            if key.value:
                current=np.empty(1413*3,np.float32);key.data.foreach_get('co',current)
                c.require(key.relative_key.as_pointer()==keys[0].as_pointer(), 'Non-basis raw key deformation is unreviewed')
                coordinates+=key.value*(current-basis)
        delta=coordinates.reshape(1413,3)-g['cape_review'][int(phase)].astype(np.float32)
        error=float(np.linalg.norm(delta,axis=1).max())
        c.require(error<2e-7,'Actual replay value mix differs from fresh unfiltered raw phase')
        checks.update(cape_raw_phase=phase,cape_raw_value_mix_max_error_m=error,
                      visible_equipped_surfaces=42,cape_real_physics_replayed=True)
    return checks


m.m.initialize_render_guards=initialize
m.m.guard_render_state=guard
if __name__=='__main__':m.m.main()
