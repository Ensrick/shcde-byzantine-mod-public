"""Release graded mantle rest pressure, retaining every actual sewn anchor."""
import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import dump,fit,frame,sha
from feedback import check_goals


def points(obj):
    return np.array([list(v.co) for v in obj.data.vertices],dtype=np.float32)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--bootstrap',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--fit-safe-support',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    prior=json.loads((args.bootstrap/'bootstrap.json').read_text())
    recipe=json.loads((args.bootstrap/'prepare.json').read_text())
    assert prior['status'].startswith('PASS')
    assert sha(args.bootstrap/'cloak_0_carrier.blend')==prior['carrier_scene_sha256']
    assert sha(args.bootstrap/'cloak_0_native.npz')==prior['bank_sha256']
    assert prior['prepared_source_sha256']==recipe['candidate_sha256']
    assert prior['prepared_source_sha256']=='0c96b6481cafebbc23f564407bd5bf7233942fc87791ee433b9d200c45438040'
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.bootstrap/'cloak_0_carrier.blend'),load_ui=False,use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    obj=bpy.data.objects['R26 | native mantle']
    source=bpy.data.objects['R23 | native mantle']
    assert obj!=source and obj.data!=source.data
    original=points(source)
    initial=points(obj)
    topology=[tuple(p.vertices) for p in obj.data.polygons]
    cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
    old=obj.vertex_groups[cloth.settings.vertex_group_mass]
    weights={v.index:next((g.weight for g in v.groups if g.group==old.index),0.) for v in obj.data.vertices}
    hard=sorted(i for i,w in weights.items() if w>=.999)
    graded=sorted(i for i,w in weights.items() if 0.<w<.999)
    assert len(hard)==150 and len(graded)==339 and max(weights[i] for i in graded)<=.550001
    assert all(weights[i]==1. for i in hard),'Do not strengthen near-hard source weights silently'
    released=set(graded)
    if args.fit_safe_support:
        # Retain soft pressure only where its original targets, edges and face
        # interiors stay outside the exact moving cape's contact radius.
        carrier=bpy.data.objects['R26 | immutable cloak_0 actual surface']
        try:
            check_goals(obj,carrier,'original mantle supports',args.out/'original_goal_conflicts.json')
        except AssertionError:
            proof=json.loads((args.out/'original_goal_conflicts.json').read_text())
            assert proof['status']=='FAIL'
            released=set(proof['conflicting_positive_ids']) & set(graded)
        else:
            raise AssertionError('Known conflicting baseline must fail before selective support correction')
        assert released and released<set(graded),'Selective support must retain nonempty graded coverage'
    group=obj.vertex_groups.new(name='R26 | retained sewn collar and front fastening')
    group.add(hard,1.,'REPLACE')
    for index in sorted(set(graded)-released):
        group.add([index],weights[index],'REPLACE')
    cloth.settings.vertex_group_mass=group.name
    accuracy_before=dict(quality=cloth.settings.quality,collision_quality=cloth.collision_settings.collision_quality)
    cloth.settings.quality=32
    cloth.collision_settings.collision_quality=24
    assert np.array_equal(points(obj),initial) and topology==[tuple(p.vertices) for p in obj.data.polygons]
    assert np.array_equal(points(source),original) and source.vertex_groups.get(group.name) is None
    assert cloth.collision_settings.use_collision and cloth.collision_settings.use_self_collision
    new_hard={v.index for v in obj.data.vertices if any(g.group==group.index and g.weight>=.999 for g in v.groups)}
    assert new_hard==set(hard)
    if args.fit_safe_support:
        for mod in list(obj.modifiers):
            if mod.type=='SOLIDIFY':
                obj.modifiers.remove(mod)
        check_goals(obj,carrier,'selectively supported mantle',args.out/'retained_goals.json')
    # This changes only new R26 support weights, not the original garment or
    # baked cape. Complete hard-target and actual surface gates still run first.
    recipe=copy.deepcopy(recipe)
    recipe['status']='PREPARED; secured mantle support trial; native and appearance gates pending'
    recipe['parent_candidate_sha256']=prior['prepared_source_sha256']
    recipe['mantle_support_trial']=dict(hard_ids=hard,released_graded_ids=sorted(released),
        retained_graded_ids=sorted(set(graded)-released),
        released_weights=[weights[i] for i in sorted(released)],retained_sewing_frame='mixamorig:Spine2',
        initial_geometry_unchanged=True,protected_source_unchanged=True,
        accuracy_before=accuracy_before,accuracy_after=dict(quality=32,collision_quality=24),
        scope='Selective feasible support and native rendered sheet' if args.fit_safe_support else 'Whole graded-support isolation',
        no_mass_or_wind_change=True)
    recipe['garments'][0]['graded_pins']=len(set(graded)-released)
    recipe['garments'][0]['hard_pins']=150
    recipe['garments'][0]['quality']=32
    recipe['garments'][0]['collision_quality']=24
    if args.fit_safe_support:
        recipe['garments'][0]['rendered_thickness']=0.
        recipe['garments'][0]['surface_only']=True
    bpy.context.preferences.filepaths.save_version=0
    target=args.out/'cloak_0_carrier.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    recipe['candidate_sha256']=sha(target)
    dump(args.out/'prepare.json',recipe)
    for name in ('cloak_0_native.npz','bootstrap_bones.npz'):
        shutil.copy2(args.bootstrap/name,args.out/name)
        assert sha(args.bootstrap/name)==sha(args.out/name)
    dump(args.out/'bootstrap.json',dict(status='PASS reused exact validated cape; mantle changed and untested',
        prepared_source_sha256=recipe['candidate_sha256'],carrier_scene_sha256=sha(target),
        bank_sha256=sha(args.out/'cloak_0_native.npz'),parent_bootstrap_sha256=sha(args.bootstrap/'bootstrap.json'),
        boundary='Cape native bank and full481 integer QA inherited unchanged; mantle requires new input/native/final checks'))
    shutil.copy2(HERE/'mantle_support_trial.py',args.out/'mantle_support_trial.py')
    print('R26 SECURED MANTLE TRIAL PREPARED',len(hard),len(released),len(set(graded)-released),recipe['candidate_sha256'],flush=True)


if __name__=='__main__':
    main()
