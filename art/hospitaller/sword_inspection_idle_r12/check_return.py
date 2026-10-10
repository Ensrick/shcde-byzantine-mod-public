"""Actual saved world-space cloth loop drift and held blade-aware gaze."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    r=json.loads(a.source.with_name('bake.json').read_text())
    assert sha(a.source)==r['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    first={}
    for g in r['garments']:
        obj=bpy.data.objects[g['display']]
        for mod in obj.modifiers:
            if mod.type in ('SMOOTH','SOLIDIFY','SUBSURF'):
                mod.show_viewport=False
    for frame in (61,301):
        scene.frame_set(frame)
        for g in r['garments']:
            obj=bpy.data.objects[g['display']]
            points,_=fit.evaluated(obj)
            array=np.array([list(v) for v in points])
            if frame==61:
                first[g['role']]=array
            else:
                delta=np.linalg.norm(array-first[g['role']],axis=1)
                first[g['role']]=dict(maximum_world_delta=float(delta.max()),mean_world_delta=float(delta.mean()),
                    height_world=float(np.ptp(array[:,2])),vertices=len(array))
    blade=bpy.data.objects[SWORD[0]]
    lo,hi=min(v.co.x for v in blade.data.vertices),max(v.co.x for v in blade.data.vertices)
    focus=Vector((hi-.55*(hi-lo),0,0))
    gaze=[]
    for frame in np.arange(154,203,.5):
        scene.frame_set(int(frame),subframe=frame%1)
        head=rig.pose.bones[P+'Head']
        eye=fit.world(rig,head)@Vector((0,.55,.1))
        direction=(blade.matrix_world@focus-eye).normalized()
        forward=fit.world(rig,head).to_quaternion()@Vector((0,0,1))
        gaze.append(dict(frame=float(frame),error_degrees=math.degrees(forward.angle(direction))))
    result=dict(candidate_sha256=r['candidate_sha256'],cloth_world_loop=first,gaze=gaze,
        maximum_saved_gaze_error_degrees=max(g['error_degrees'] for g in gaze),
        source_file_unchanged=True,live_physics=False,
        criterion='Approximate helmet-forward toward blade, five degrees; not an exact ocular target or native joint limit')
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print('SAVED RETURN/Gaze',json.dumps(first),result['maximum_saved_gaze_error_degrees'],flush=True)
    assert result['maximum_saved_gaze_error_degrees']<5


if __name__=='__main__':
    main()
