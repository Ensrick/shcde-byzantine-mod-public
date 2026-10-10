"""Reproduce hidden-object stale matrix RED and actual enabled-depsgraph GREEN."""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    bake=json.loads(a.source.with_name('bake.json').read_text())
    build=json.loads(Path(bake['body_build']).read_text())
    assert sha(a.source)==bake['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    rig,scene=bpy.data.objects['Templar'],bpy.context.scene

    def measure():
        return {name:float(np.max(np.abs(np.array(fit.world(rig,rig.pose.bones[P+record['bone']]).inverted()
                      @bpy.data.objects[name].matrix_world)-np.array(record['matrix']))))
                for name,record in build['mounts'].items()}

    scene.frame_set(181)
    before=measure()
    visible=[n for n in before if not bpy.data.objects[n].hide_render]
    assert max(before.values())>.01 and max(before[n] for n in visible)<3e-5
    for name in build['mounts']:
        bpy.data.objects[name].hide_viewport=False
        bpy.data.objects[name].hide_set(False)
    fit.update()
    after=[]
    for frame in (61,121.5,181,241.5,301):
        scene.frame_set(int(frame),subframe=frame%1)
        after.append(dict(frame=frame,mount_errors=measure()))
    assert max(v for r in after for v in r['mount_errors'].values())<3e-5
    result=dict(candidate_sha256=bake['candidate_sha256'],before=before,visible=visible,after=after,
        source_file_unchanged=True,render_visibility_unchanged=True,
        meaning='Audit evaluation correction; hidden alternate geometry/cloth motion not certified')
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print('ACTUAL hidden stale RED; evaluated native mounts GREEN',flush=True)


if __name__=='__main__':
    main()
