"""Double native frame sampling while preserving the actual R23 actor poses."""
import argparse
import copy
import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bake import compact_assets,dump,fit,frame,prior,sha
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import pose
from build_idle import put


def triangles_sha(faces):
    return hashlib.sha256(np.asarray(faces,dtype=np.int32).tobytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(args.source)=='ea98aa7fef4ea9ff979c545a2b8f4566691782b1294e349f5014b873e2c0e13f'
    import json
    recipe=json.loads(args.source.with_name('prepare.json').read_text())
    assert recipe['candidate_sha256']==sha(args.source)
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'dense_clock_stage.py').write_bytes(Path(__file__).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene.render.fps==30 and scene.render.fps_base==1.
    for item in scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    garments={role:bpy.data.objects['R26 | native '+role] for role in ('mantle','cloak')}
    for obj in garments.values():
        cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
        with bpy.context.temp_override(object=obj,active_object=obj,point_cache=cloth.point_cache):
            bpy.ops.ptcache.free_bake()
    rig=bpy.data.objects['Templar']
    assert not rig.animation_data.nla_tracks
    warmup=rig.animation_data.action
    original=bpy.data.actions[recipe['original_action']]
    before=compact_assets()
    fixtures=list(bpy.data.collections['R26 | actual equipped native contacts'].objects)
    assert len(fixtures)==17
    sources=[bpy.data.objects[o.name.removeprefix('R26 | actual contact ')] for o in fixtures]
    static_actions=[]
    for item in [*sources,*fixtures]:
        animation=item.animation_data
        if animation:
            assert not animation.nla_tracks and not animation.drivers,(item.name,'Unsupported independent motion')
            if animation.action:
                curves=prior.ac.channelbag(animation.action,animation.action_slot).fcurves
                assert len(curves)==10,(item.name,'Unexpected socket channels')
                for curve in curves:
                    assert curve.data_path in ('location','rotation_quaternion','scale')
                    assert not curve.modifiers and curve.extrapolation=='CONSTANT'
                    points=curve.keyframe_points
                    assert len(points)==481 and all(p.interpolation=='LINEAR' for p in points)
                    assert all(p.co.y==points[0].co.y for p in points),(item.name,'Nonconstant socket action')
                static_actions.append(dict(object=item.name,action=animation.action.name,
                    channels=len(curves),constant_keys=481,retimed=False))
        keys=item.data.shape_keys
        assert not keys or not keys.animation_data or (not keys.animation_data.action and
            not keys.animation_data.drivers and not keys.animation_data.nla_tracks)
    keyed,previous,references={}, {}, {}
    for capture,phases in ((False,np.arange(1.,241.,.25)),(True,np.arange(1.,241.001,.25))):
        rig.animation_data.action=original if capture else warmup
        for phase in phases:
            frame(float(phase))
            at=float(481+2*(phase-1) if capture else 1+2*(phase-1))
            values=pose(rig)
            for name,row in values.items():
                rotation=np.asarray(row['rotation'],dtype=np.float64)
                if name in previous and float(rotation@previous[name])<0.:
                    rotation=-rotation
                previous[name]=rotation.copy()
                for path,value in (('rotation_quaternion',rotation),('location',row['location']),('scale',row['scale'])):
                    put(keyed,f'pose.bones["{name}"].'+path,value,at)
            meshes={}
            for item in sources:
                surface=fit.evaluated(item)
                meshes[item.name]=(np.asarray(surface[0],dtype=np.float32),triangles_sha(surface[1]))
            references[at]=dict(bones=np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones]),meshes=meshes)
            if float(phase).is_integer() and int(phase)%60==0:
                print('R26 DENSE CLOCK REFERENCE',capture,phase,flush=True)
    rig.animation_data.action=None
    native_action=prior.ac.write_keys('R26 | 60fps native exact quarter-sampled actor',rig,keyed)
    native_action.use_fake_user=True
    cloak=garments['cloak']
    keys=cloak.data.shape_keys
    assert keys and keys.animation_data and keys.animation_data.action
    dressing=keys.animation_data.action
    shifted=dressing.copy()
    shifted.name='R26 | 60fps native dressing input only'
    keys.animation_data.action=shifted
    for curve in prior.ac.channelbag(shifted,keys.animation_data.action_slot).fcurves:
        for point in curve.keyframe_points:
            for coordinate in (point.co,point.handle_left,point.handle_right):
                coordinate.x=1+2*(coordinate.x-1)
        curve.update()
    # The old 30fps carrier is preserved but never used by the denser bake.
    old=bpy.data.objects['R26 | immutable cloak_0 actual surface']
    for mod in old.modifiers:
        if mod.type=='COLLISION':
            mod.show_viewport=mod.show_render=False
    old.hide_render=True
    scene.render.fps=60
    scene.frame_start=1
    scene.frame_end=961
    for obj in garments.values():
        cloth=next(m for m in obj.modifiers if m.type=='CLOTH')
        cloth.point_cache.frame_start=1
        cloth.point_cache.frame_end=961
    maximum_bone=maximum_surface=maximum_copy=0.
    for at,expected in references.items():
        frame(at)
        current=np.array([np.array(fit.world(rig,b)) for b in rig.pose.bones])
        maximum_bone=max(maximum_bone,float(np.abs(current-expected['bones']).max()))
        for source,fixture in zip(sources,fixtures):
            surface=fit.evaluated(source)
            coords=np.asarray(surface[0],dtype=np.float32)
            maximum_surface=max(maximum_surface,float(np.abs(coords-expected['meshes'][source.name][0]).max()))
            assert triangles_sha(surface[1])==expected['meshes'][source.name][1]
            copied=fit.evaluated(fixture)
            assert copied[1]==surface[1]
            maximum_copy=max(maximum_copy,float(np.abs(np.asarray(copied[0])-coords).max()))
        if at.is_integer() and int(at)%120==0:
            print('R26 DENSE CLOCK VERIFY',at,maximum_bone,maximum_surface,maximum_copy,flush=True)
    dump(args.out/'source_pose_check.json',dict(
        status='PASS' if max(maximum_bone,maximum_surface,maximum_copy)<2e-6 else 'FAIL',
        phases=len(references),maximum_bone_error=maximum_bone,maximum_surface_error=maximum_surface,
        maximum_copy_error=maximum_copy,threshold=2e-6,source_sha256=sha(args.source),
        boundary='All keyed source quarters; input dressing/private cloak Body checked independently before physics.'))
    assert max(maximum_bone,maximum_surface,maximum_copy)<2e-6
    after=compact_assets()
    assert all(after.get(category,{}).get(name)==value for category,items in before.items() for name,value in items.items())
    frame(1)
    recipe=copy.deepcopy(recipe)
    recipe['parent_candidate_sha256']=sha(args.source)
    recipe['status']='PREPARED; denser native sampling; native/contact/appearance pending'
    recipe['native_sampling']=dict(fps=60,output_fps=30,frame_start=1,frame_end=961,capture_start=481,
        capture_end=961,output_sample_step=.5,pre_roll_old_clock_scale=2,
        references=len(references),capture_references=961,pre_roll_references=960,
        maximum_source_bone_error=maximum_bone,maximum_source_surface_error=maximum_surface,
        maximum_fixture_copy_error=maximum_copy,topology_exact=True,original_assets_unchanged=True,
        original_action=original.name,native_action=native_action.name,
        native_dressing_action=shifted.name,original_dressing_action=dressing.name,
        static_socket_actions=static_actions,
        quaternion_copy='Exact raw components; optional all-component sign reversal only, never normalization',
        source_step=.25,scope='Native60fps, identical physical duration and sampled source motion; '
        'no mass/wind/quality/radii/pins/rest/material change; old C0 must not be reused')
    target=args.out/'inspection_native.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    recipe['candidate_sha256']=sha(target)
    dump(args.out/'prepare.json',recipe)
    (args.out/'dense_clock_stage.py').write_bytes(Path(__file__).read_bytes())
    print('R26 DENSE CLOCK PREPARED',recipe['native_sampling'],flush=True)


if __name__=='__main__':
    main()
