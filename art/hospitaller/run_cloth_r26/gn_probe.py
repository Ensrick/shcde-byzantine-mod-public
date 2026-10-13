"""Verify native input geometry against the actual equipped fractional poses."""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from gn_contacts import create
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
    native=bpy.data.objects['R23 | native mantle']
    cloth=next(mod for mod in native.modifiers if mod.type=='CLOTH')
    collection=bpy.data.collections.new('R26 | exact native input test')
    bpy.context.scene.collection.children.link(collection)
    sources=[bpy.data.objects['Foot R1 | body'] if o.name=='R24 | source-tracked actual closed body' else o
             for o in fixtures(cloth)]
    pairs=[(source,create(source,collection,*fit.evaluated(source))) for source in sources]
    report=dict(source_sha256=SOURCE_SHA,blender=bpy.app.version_string,
                source_documentation='https://docs.blender.org/manual/en/5.0/modeling/geometry_nodes/input/scene/object_info.html',
                relative_noninstance_object_info=True,identity_collision_transforms=True,
                original_source_unmodified=True,rows=[])
    for phase in np.arange(1,481.001,.5):
        frame(float(phase))
        errors=[]
        for source,target in pairs:
            a,af=fit.evaluated(source)
            b,bf=fit.evaluated(target)
            if len(a)!=len(b) or af!=bf:
                dump(args.out/'failure.json',dict(phase=float(phase),source=source.name,
                     source_vertices=len(a),target_vertices=len(b),source_faces=af,target_faces=bf,
                     source_coordinates=[list(p) for p in a],target_coordinates=[list(p) for p in b],
                     helper_sha256=sha(Path(__file__))))
            assert len(a)>0 and len(a)==len(b) and af==bf,(source.name,len(a),len(b))
            error=float(np.abs(np.array(a)-np.array(b)).max())
            assert error<2e-6,(source.name,error)
            errors.append(dict(source=source.name,target=target.name,vertices=len(a),triangles=len(af),error=error))
        report['rows'].append(dict(frame=float(phase),inputs=errors))
        if phase%60==0:
            print('R26 INPUTS',phase,max(r['error'] for r in errors),flush=True)
    report.update(samples=len(report['rows']),maximum_world_error=max(r['error'] for row in report['rows'] for r in row['inputs']),
                  topology_identical=True,threshold=2e-6,passed=True,
                  limits='Source surface following only; not cloth contact freedom, closed-volume coverage or visual quality')
    dump(args.out/'inputs.json',report)
    bpy.context.preferences.filepaths.save_version=0
    frame(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'inspection_inputs.blend'),compress=True)
    print('R26 INPUTS VERIFIED',report['maximum_world_error'],flush=True)


if __name__=='__main__':
    main()
