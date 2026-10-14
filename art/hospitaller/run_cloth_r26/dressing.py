"""Native dressing pre-roll from separated cloth, with fixed fabric metrics."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion,Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cape_local_fit import collar_and_registration,relax
from geometry import contacts,self_clearance
from seam_fit import edge_hits
from triangles import explicit
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,prior,sha
sys.path.insert(0,str(HERE.parent/'run_mantle_weight_r25'))
from clean_preflight import surface


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mantle-stage',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--collar-radius',type=float,default=.65)
    p.add_argument('--seam-rear',type=float,default=0.)
    p.add_argument('--seam-lower',type=float,default=0.)
    p.add_argument('--seam-only',action='store_true')
    p.add_argument('--seam-tilt',type=float,default=0.)
    p.add_argument('--cape-body-outer',type=float,default=.003)
    p.add_argument('--cape-thickness',type=float,default=.008)
    p.add_argument('--cape-offset',type=float,default=-1.)
    p.add_argument('--cape-surface-only',action='store_true')
    p.add_argument('--mantle-self-distance',type=float)
    p.add_argument('--mantle-thickness',type=float)
    p.add_argument('--self-distance',type=float,default=.003)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert .65<=args.collar_radius<=.675
    assert -.05<=args.seam_rear<=.075 and -.025<=args.seam_lower<=.10
    assert .003<=args.self_distance<=.016
    assert abs(args.seam_tilt)<=30 and .003<=args.cape_body_outer<=.035
    assert .001<=args.cape_thickness<=.008 and -1<=args.cape_offset<=1
    recipe=json.loads(args.mantle_stage.with_name('prepare.json').read_text())
    assert sha(args.mantle_stage)==recipe['candidate_sha256']
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.mantle_stage),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    mantle=bpy.data.objects['R26 | native mantle']
    if args.mantle_thickness is not None:
        assert .003<=args.mantle_thickness<=.006
        next(m for m in mantle.modifiers if m.type=='SOLIDIFY').thickness=args.mantle_thickness
        recipe['garments'][0]['rendered_thickness']=args.mantle_thickness
    if args.mantle_self_distance is not None:
        assert .003<=args.mantle_self_distance<=.007
        next(m for m in mantle.modifiers if m.type=='CLOTH').collision_settings.self_distance_min=args.mantle_self_distance
        recipe['garments'][0]['self_distance']=args.mantle_self_distance
    source=bpy.data.objects['R21 | native cloak']
    raw=bpy.data.objects['Hospitaller back cape']
    obj=source.copy()
    obj.data=source.data.copy()
    obj.name='R26 | native cloak'
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render=obj.hide_viewport=False
    obj.hide_set(False)
    assert obj.data.shape_keys is None
    for mod in obj.modifiers:
        mod.show_viewport=mod.show_render=False
    shell=next(m for m in obj.modifiers if m.type=='SOLIDIFY')
    shell.thickness=args.cape_thickness
    shell.offset=args.cape_offset
    if args.cape_surface_only:
        obj.modifiers.remove(shell)
    original=np.array([list(raw.matrix_world@v.co) for v in raw.data.vertices])
    goals,registered,registration=collar_and_registration(original,bpy.data.objects['Templar'],args.collar_radius)
    displacement=np.array([0.,args.seam_rear,-args.seam_lower])
    goals+=displacement
    registered+=displacement
    registration['centre']=(np.array(registration['centre'])+displacement).tolist()
    registration['translation']=(np.array(registration['translation'])+displacement).tolist()
    registration['maximum_rigid_world_shift']=float(np.linalg.norm(registered-original,axis=1).max())
    registration['input_seam_world_shift']=displacement.tolist()
    hinge=(goals[0]+goals[-1])*.5
    axis=(goals[-1]-goals[0])/np.linalg.norm(goals[-1]-goals[0])
    turn=np.array(Quaternion(Vector(axis),math.radians(args.seam_tilt)).to_matrix())
    original_goals=goals.copy()
    goals=(goals-hinge)@turn.T+hinge
    assert np.allclose(goals[[0,-1]],original_goals[[0,-1]],atol=1e-7)
    assert np.allclose(np.linalg.norm(np.diff(goals,axis=0),axis=1),
                       np.linalg.norm(np.diff(original[:41],axis=0),axis=1),atol=1e-7)
    registration['seam_chord_rotation_degrees']=args.seam_tilt
    registration['maximum_sewn_goal_shift_from_registered']=float(np.linalg.norm(goals-registered[:41],axis=1).max())
    assert registration['rigid_turn_degrees']<25 and registration['maximum_rigid_world_shift']<1.25
    inverse=obj.matrix_world.inverted()
    obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(v)) for v in registered],dtype=np.float32).ravel())
    obj.data.update()
    topology=explicit(obj)
    edges=np.array([tuple(e.vertices) for e in obj.data.edges])
    rest=np.linalg.norm(registered[edges[:,1]]-registered[edges[:,0]],axis=1)
    fixed=set(range(41))
    fitted=registered.copy()
    fitted[:41]=goals
    relax(fitted,edges,rest,fixed,goals,passes=300)
    ratio=np.linalg.norm(fitted[edges[:,1]]-fitted[edges[:,0]],axis=1)/rest
    margin=.023
    equipped=bpy.data.collections['R26 | actual equipped native contacts']
    fixtures={o.name:fit.evaluated(o) for o in equipped.objects}
    fixtures[mantle.name]=fit.evaluated(mantle)
    seam={name:edge_hits(goals,BVHTree.FromPolygons(*mesh,all_triangles=True)) for name,mesh in fixtures.items()}
    offset=max(1.,max(p.y for mesh in fixtures.values() for p in mesh[0])-float(fitted[:,1].min())+.10)
    assert offset<=2.5,'Unseen initial suspension allowance exceeds2.5; no bake'
    suspended=fitted+np.array([0.,offset,0.])
    obj.data.vertices.foreach_set('co',np.array([list(inverse@Vector(v)) for v in suspended],dtype=np.float32).ravel())
    obj.data.update()
    faces=[tuple(face.vertices) for face in obj.data.polygons]
    shape=surface(obj)
    checks={name:contacts([Vector(p) for p in suspended],faces,set(),*mesh,
             margin=.020+args.cape_body_outer if name=='R26 | actual contact Foot R1 | body' else margin)
            for name,mesh in fixtures.items()}
    self_gap=self_clearance([Vector(p) for p in suspended],faces,fixed,2*args.self_distance)
    report=dict(mantle_stage_sha256=sha(args.mantle_stage),registration=registration,explicit_triangles=topology,
                original_pattern=raw.name,rest_edge_range=[float(ratio.min()),float(ratio.max())],
                original_sewn_edges_preserved=True,unseen_suspension_world_y=offset,
                final_attachment_actual_segment_crossings=seam,initial_geometry=shape,initial_contacts=checks,
                initial_self_clearance=self_gap,
                point_separation_proof='Entire initial cape Y range is beyond all body/gear/mantle Y maxima by .10',
                initialization_only=True,postfilter=False,postprojection=False,
                status='INITIAL CHECKS; no native motion/appearance acceptance')
    dump(args.out/'dressing.json',report)
    np.savez_compressed(args.out/'initial_cloak.npz',original_world=original,registered_world=registered,
                        fitted_world=fitted,suspended_world=suspended,rest_lengths=rest,edges=edges,
                        triangles=np.array(faces),attachment_world=goals)
    print('R26 NATIVE DRESSING START',report['rest_edge_range'],offset,shape['disjoint_self_crossings'],seam,flush=True)
    assert not any(seam.values()),'Final sewn attachment crosses an actual layer; no native dressing'
    assert .80<=ratio.min() and ratio.max()<=1.20
    assert shape['zero_edges']==shape['degenerate_triangles']==shape['disjoint_self_crossings']==0
    assert all(r['clear'] for r in checks.values())
    assert self_gap['clear'],'Initial cloth violates native self contact radius; no bake'
    if args.mantle_self_distance is not None:
        native=next(m for m in mantle.modifiers if m.type=='CLOTH')
        assert not native.collision_settings.vertex_group_self_collisions and not native.settings.use_sewing_springs
        group=mantle.vertex_groups[native.settings.vertex_group_mass].index
        hard={v.index for v in mantle.data.vertices for g in v.groups if g.group==group and g.weight>=.999}
        points=[mantle.matrix_world@v.co for v in mantle.data.vertices]
        mantle.data.calc_loop_triangles()
        gap=self_clearance(points,[tuple(t.vertices) for t in mantle.data.loop_triangles],hard,2*args.mantle_self_distance)
        dump(args.out/'mantle_self_clearance.json',gap)
        assert gap['clear'],'Initial mantle violates native self contact radius; no bake'
    basis=obj.shape_key_add(name='Basis')
    key=obj.shape_key_add(name='R26 | unseen gradual dressing')
    key.data.foreach_set('co',np.array([list(inverse@Vector(v)) for v in fitted],dtype=np.float32).ravel())
    for phase,value in ((1,0.),(31,.06),(61,.30),(101,.68),(141,.95),(161,1.),(481,1.)):
        key.value=value
        key.keyframe_insert(data_path='value',frame=phase)
    keys=obj.data.shape_keys
    action=keys.animation_data.action
    action.name='R26 | unseen native dressing targets only'
    action.use_fake_user=True
    for curve in prior.ac.channelbag(action,keys.animation_data.action_slot).fcurves:
        curve.extrapolation='CONSTANT'
        for point in curve.keyframe_points:
            point.interpolation='BEZIER'
            point.handle_left_type=point.handle_right_type='AUTO_CLAMPED'
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    pin=obj.vertex_groups.new(name='R26 | cape shoulder attachment seam')
    exclusion=obj.vertex_groups.new(name='R26 | actual sewn edge only')
    exclusion.add(sorted(fixed),1.,'REPLACE')
    for row,weight in ((0,1.),(1,.35),(2,.10)):
        if args.seam_only and row>0:
            continue
        pin.add(list(range(row*41,(row+1)*41)),weight,'REPLACE')
    cloth.settings.vertex_group_mass=pin.name
    cloth.settings.quality=24
    cloth.settings.goal_friction=12.
    cloth.settings.use_dynamic_mesh=False
    cloth.collision_settings.vertex_group_object_collisions=exclusion.name
    cloth.collision_settings.distance_min=.020
    cloth.collision_settings.self_distance_min=args.self_distance
    cloth.point_cache.frame_start=1
    cloth.point_cache.frame_end=481
    layer=mantle.modifiers.new('R26 | baked native mantle contact','COLLISION')
    mantle.collision.thickness_outer=mantle.collision.thickness_inner=.003
    mantle.collision.cloth_friction=.2
    mantle.collision.use_normal=True
    mantle.collision.use_culling=False
    cape_contacts=bpy.data.collections.new('R26 | cape body gear and native mantle contacts')
    bpy.context.scene.collection.children.link(cape_contacts)
    body_overrides=[]
    for target in equipped.objects:
        if target.name=='R26 | actual contact Foot R1 | body' and args.cape_body_outer!=.003:
            from source_contacts import create
            target=create(bpy.data.objects['Foot R1 | body'],cape_contacts,outer=args.cape_body_outer)
            target.name='R26 | cloak-specific actual body contact'
            body_overrides.append(target.name)
        else:
            cape_contacts.objects.link(target)
    assert len(body_overrides)==int(args.cape_body_outer!=.003),body_overrides
    cape_contacts.objects.link(mantle)
    cloth.collision_settings.collection=cape_contacts
    for garment in (mantle,obj):
        native=next(m for m in garment.modifiers if m.type=='CLOTH')
        native.show_viewport=native.show_render=True
    recipe['garments'].append(dict(role='cloak',object=obj.name,vertices=len(obj.data.vertices),hard_pins=41,
                                  graded_pins=0 if args.seam_only else 82,
                                  input_seam_world_shift=displacement.tolist(),
                                  self_distance=args.self_distance,
                                  seam_chord_rotation_degrees=args.seam_tilt,
                                  body_collision_outer=args.cape_body_outer,
                                  rendered_thickness=0. if args.cape_surface_only else args.cape_thickness,
                                  rendered_offset=args.cape_offset,surface_only=args.cape_surface_only,
                                  body_collision_override_objects=body_overrides,
                                  explicit_triangles=topology,native_distance=.020,
                                  input_shape_keys_only=True,unseen_dressing_end=161,
                                  dressing_receipt_sha256=sha(args.out/'dressing.json')))
    recipe.update(parent_prepare_sha256=sha(args.mantle_stage.with_name('prepare.json')),
                  status='PREPARED; native dressing/run/contact/appearance checks pending')
    frame(1)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_native.blend'),compress=True)
    recipe['candidate_sha256']=sha(args.out/'inspection_native.blend')
    dump(args.out/'prepare.json',recipe)


if __name__=='__main__':
    main()
