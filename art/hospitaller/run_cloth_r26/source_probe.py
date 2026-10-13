"""Verify cloned native collision surfaces at all fractional startup/run phases."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from source_contacts import create
from native_probe import fixtures,SOURCE_SHA
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import dump,fit,frame,sha


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--scene',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(args.scene)==SOURCE_SHA
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.scene),load_ui=False,use_scripts=False)
    for item in bpy.context.scene.objects:
        for mod in item.modifiers:
            if mod.type=='CLOTH':
                mod.show_viewport=mod.show_render=False
    frame(1)
    cloth=next(mod for mod in bpy.data.objects['R23 | native mantle'].modifiers if mod.type=='CLOTH')
    sources=[bpy.data.objects['Foot R1 | body'] if o.name=='R24 | source-tracked actual closed body' else o
             for o in fixtures(cloth)]
    collection=bpy.data.collections.new('R26 | actual equipped native contacts')
    bpy.context.scene.collection.children.link(collection)
    fields=('thickness_outer','thickness_inner','cloth_friction','use_culling','use_normal')
    before={o.name:[getattr(o.collision,k) for k in fields] for o in sources}
    pairs=[(o,create(o,collection)) for o in sources]
    assert before=={o.name:[getattr(o.collision,k) for k in fields] for o in sources},'Collision properties shared with original'
    report=dict(source_sha256=SOURCE_SHA,blender=bpy.app.version_string,rows=[],original_collision_properties_unchanged=True)
    for phase in np.arange(1,481.001,.5):
        frame(float(phase))
        errors=[]
        for source,target in pairs:
            a,af=fit.evaluated(source)
            b,bf=fit.evaluated(target)
            assert len(a)>0 and len(a)==len(b) and af==bf,(float(phase),source.name,len(a),len(b))
            error=float(np.abs(np.array(a)-np.array(b)).max())
            assert error<2e-6,(source.name,error)
            errors.append(dict(source=source.name,target=target.name,vertices=len(a),triangles=len(af),error=error))
        report['rows'].append(dict(frame=float(phase),inputs=errors))
        if phase%60==0:
            print('R26 SOURCE INPUTS',phase,max(r['error'] for r in errors),flush=True)
    report.update(samples=len(report['rows']),maximum_world_error=max(r['error'] for row in report['rows'] for r in row['inputs']),
                  topology_identical=True,threshold=2e-6,passed=True,
                  limits='Evaluated source following only; not cloth contact freedom, closed-volume coverage or visual quality')
    dump(args.out/'inputs.json',report)
    bpy.context.preferences.filepaths.save_version=0
    frame(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_inputs.blend'),compress=True)
    report['candidate_sha256']=sha(args.out/'inspection_inputs.blend')
    dump(args.out/'inputs.json',report)
    print('R26 SOURCE INPUTS VERIFIED',report['maximum_world_error'],flush=True)


if __name__=='__main__':
    main()
