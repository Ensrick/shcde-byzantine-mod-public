"""Retain the protected hanging garment shape in its actual new spine-bone frame."""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

import importlib.util
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('rest_build',HERE/'build.py')
build=importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    receipt=json.loads((args.source.parent/'fit.json').read_text())
    assert build.sha(args.source)==receipt['candidate_sha256']
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(270)
    records=[]
    board=bpy.data.objects[next(g['object'] for g in receipt['gear'] if g['object'].endswith('Shield_Main'))]
    board_points,board_faces=build.fit.evaluated(board)
    yaw=build.math.radians(receipt['shield_pose_search']['yaw'])
    behind=Vector((-build.math.sin(yaw),build.math.cos(yaw),0))
    for role in ('mantle','cloak'):
        old=bpy.data.objects['Foot R1 | '+role]
        # The seed already follows Spine2. Do not move its lower pinned-back centroid to the neck.
        assert old.parent_bone=='mixamorig:Spine2'
        matrix=old.matrix_world.copy()
        new=old.copy()
        new.data=old.data.copy()
        new.name='R6 | fitted static '+role
        scene.collection.objects.link(new)
        new.animation_data_clear()
        new.parent=None
        new.matrix_world=matrix
        for modifier in list(new.modifiers):
            if modifier.type in ('CLOTH','COLLISION'):
                new.modifiers.remove(modifier)
        new.hide_render=new.hide_viewport=False
        new.hide_set(False)
        build.fit.update()
        new.matrix_world=matrix
        build.fit.update()
        after=[m for m in new.modifiers if m.type in ('SMOOTH','SUBSURF','SOLIDIFY')]
        for modifier in after:
            modifier.show_viewport=False
        build.fit.update()
        points,faces=build.fit.evaluated(new)
        before=[p.copy() for p in points]
        contact=build.fit.clear_surface(points,faces,board_points,board_faces,behind,step=.006,iterations=160)
        for vertex,point in zip(new.data.vertices,points):
            vertex.co=matrix.inverted()@point
        new.data.update()
        for modifier in after:
            modifier.show_viewport=True
        build.fit.update()
        final_points,final_faces=build.fit.evaluated(new)
        final_crossings=len(build.fit.crossings(final_points,final_faces,board_points,board_faces))
        print('STATIC BOARD FIT',role,contact,'evaluated',final_crossings,flush=True)
        records.append(dict(role=role,seed=old.name,vertices=len(new.data.vertices),
            source_bone_frame=old.parent_bone,live_physics=False,native_solver=False,
            new_vertex_edits=sum((a-b).length>1e-6 for a,b in zip(before,points)),board_fit=contact,
            evaluated_shield_crossings=final_crossings,final_mesh=new.name,
            scope='Frozen standing-derived seed in new static spine frame; localized fit behind held board, not motion approval'))
    bpy.context.preferences.filepaths.save_version=0
    output=args.out/'rest_frozen_r6.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
    receipt.update(candidate_sha256=build.sha(output),prepared_sha256=build.sha(args.source),
        static_cloth=records,cloth_status='Standing-derived hanging shapes frozen in actual new Spine2 frame; no new live simulation')
    (args.out/'fit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(records),flush=True)


if __name__=='__main__':
    main()
