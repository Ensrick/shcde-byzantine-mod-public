"""Fresh-open R6 preservation and actual saved R7 native guard coverage."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import sha, ac
from guard import P, RestGuard
spec = importlib.util.spec_from_file_location('r6_audit',HERE.parent/'rest_pose_r6/audit.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def mesh_signature(obj):
    weights = [[(g.group,g.weight) for g in v.groups] for v in obj.data.vertices]
    return (prior.signature(obj), hashlib.sha256(json.dumps(weights).encode()).hexdigest())


def action_signature(action):
    records=[]
    for slot in action.slots:
        bag = ac.channelbag(action,slot)
        if bag:
            for curve in bag.fcurves:
                records.append([slot.identifier,curve.data_path,curve.array_index,curve.extrapolation,
                    [[tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.handle_left_type,p.handle_right_type,p.interpolation,p.easing]
                     for p in curve.keyframe_points]])
    return hashlib.sha256(json.dumps(records).encode()).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--candidate',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(args.baseline)=='7ffa7d6dba4d97ab0e6cb83669ee2174199b5a1039a059ac16fab6bb1f21602d'
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.baseline),load_ui=False,use_scripts=False)
    bpy.context.scene.frame_set(270)
    rig=bpy.data.objects['Templar']
    meshes={o.name:mesh_signature(o) for o in bpy.data.objects if o.type=='MESH'}
    rest={b.name:np.array(b.matrix_local) for b in rig.data.bones}
    pose={b.name:(tuple(b.rotation_quaternion),tuple(b.location),tuple(b.scale)) for b in rig.pose.bones}
    actions={a.name:action_signature(a) for a in bpy.data.actions}
    baseline_guard=RestGuard(rig)
    try:
        baseline_guard.check()
        raise AssertionError('R6 passes new guard')
    except ValueError as error:
        red=str(error)
    body=bpy.data.objects['Foot R1 | body']
    groups={g.index for g in body.vertex_groups if 'RightHand' in g.name}
    ids={v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in groups)>.999}
    bp,bf=prior.fit.evaluated(body)
    edges={tuple(sorted((a,b))) for f in bf if set(f)<=ids for a,b in zip(f,f[1:]+f[:1])}
    assert ids and edges, 'Empty rigid hand region'
    lengths={edge:(bp[edge[0]]-bp[edge[1]]).length for edge in edges}
    bpy.ops.wm.open_mainfile(filepath=str(args.candidate),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    bpy.context.scene.frame_set(270)
    assert all(mesh_signature(bpy.data.objects[n])==s for n,s in meshes.items())
    assert all(np.array_equal(np.array(b.matrix_local),rest[b.name]) for b in rig.data.bones)
    assert all(action_signature(bpy.data.actions[n])==s for n,s in actions.items())
    allowed={P+'Right'+n for n in ('Arm','ForeArm','Hand')}
    changed=[]
    for bone in rig.pose.bones:
        now=(tuple(bone.rotation_quaternion),tuple(bone.location),tuple(bone.scale))
        old=pose[bone.name]
        delta=max(abs(a-b) for va,vb in zip(now,old) for a,b in zip(va,vb))
        assert bone.name in allowed or delta<1e-6, 'Unrelated pose change: '+bone.name
        if delta>1e-6:
            changed.append(bone.name)
    assert set(changed)==allowed
    guard=RestGuard(rig)
    samples=[]
    for frame in (1,60.5,135,269.5,270):
        bpy.context.scene.frame_set(int(frame),subframe=frame%1)
        samples.append(dict(frame=frame,**guard.check()))
    cp,cf=prior.fit.evaluated(bpy.data.objects['Foot R1 | body'])
    strain=max(abs((cp[a]-cp[b]).length/length-1) for (a,b),length in lengths.items() if length>1e-6)
    assert strain<.02
    result=dict(baseline_sha256=sha(args.baseline),candidate_sha256=sha(args.candidate),
        preserved_meshes_and_weights=len(meshes),preserved_rest_bones=len(rest),
        preserved_action_curve_sets=len(actions),changed_pose_bones=changed,
        baseline_RED=red,native_profile=guard.native_profile(),constant_pose_samples=samples,
        rigid_hand_region=dict(vertices=len(ids),edges=len(edges),max_edge_strain_from_r6=strain),
        limitations=['Static rest only, not complete actions or clinical joint ROM',
                     'Rigid hand region excludes wrist-weight transition and sleeve',
                     'Garment/body contact cleanup remains open; no game installation'])
    (args.out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    main()
