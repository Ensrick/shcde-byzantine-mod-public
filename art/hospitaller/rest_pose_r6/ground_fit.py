"""Keep the new sword tip off the ground by reducing, not increasing, wrist bend."""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'tools'))
import anim_cookbook as ac
spec = importlib.util.spec_from_file_location('rest_build',HERE/'build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    receipt = json.loads((args.source.parent/'fit.json').read_text())
    assert sha(args.source)==receipt['candidate_sha256']
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    scene,rig = bpy.context.scene,bpy.data.objects['Templar']
    scene.frame_set(270)
    rig.animation_data.action.use_fake_user=True
    rig.animation_data_clear()
    hand=rig.pose.bones['mixamorig:RightHand']
    forearm=rig.pose.bones['mixamorig:RightForeArm']
    original=build.fit.world(rig,hand).to_quaternion()
    axis=original @ Vector((0,1,0))
    lower=(build.fit.position(rig,forearm,True)-build.fit.position(rig,forearm)).normalized()
    angle=axis.angle(lower)
    trials=[]
    for degrees in (0,5,10,15):
        turn=axis.rotation_difference(lower)
        candidate=original if not degrees else original.slerp(turn@original,min(1,math.radians(degrees)/angle))
        build.fit.set_rotation(rig,hand,candidate)
        for gear in receipt['gear']:
            if gear['bone']=='RightHand':
                bpy.data.objects[gear['object']].matrix_world=build.fit.world(rig,hand) @ build.Matrix(gear['mount'])
        build.fit.update()
        body,faces=build.fit.evaluated(bpy.data.objects['Foot R1 | body'])
        bottom=min(p.z for gear in receipt['gear'] if gear['bone']=='RightHand'
                   for p in build.fit.evaluated(bpy.data.objects[gear['object']])[0])
        intersections={}
        for gear in receipt['gear']:
            if gear['bone']=='RightHand' and not gear['object'].endswith('Hild_low'):
                points,triangles=build.fit.evaluated(bpy.data.objects[gear['object']])
                intersections[gear['object']]=len(build.fit.crossings(points,triangles,body,faces))
        trials.append(dict(wrist_bend_reduced_degrees=degrees,sword_lowest_z=bottom,metal_body_crossings=intersections))
        if bottom>.06 and not any(intersections.values()):
            break
    assert bottom>.06 and not any(intersections.values()),'No bounded wrist relaxation gives ground and body clearance'
    keys={}
    for bone in rig.pose.bones:
        prefix=f'pose.bones["{bone.name}"]'
        for path,values in [('rotation_quaternion',bone.rotation_quaternion),('location',bone.location),('scale',bone.scale)]:
            build.put(keys,prefix+'.'+path,values)
    ac.write_keys('Foot R6 | reviewed upright rest static',rig,keys)
    scene.frame_set(270)
    bpy.context.preferences.filepaths.save_version=0
    output=args.out/'rest_prepared_r6.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
    receipt.update(candidate_sha256=sha(output),pre_ground_fit_sha256=sha(args.source),ground_fit=trials)
    (args.out/'fit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(trials),flush=True)


if __name__=='__main__':
    main()
