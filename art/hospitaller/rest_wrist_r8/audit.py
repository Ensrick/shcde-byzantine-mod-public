"""Fresh-open assets, original action curves, static guard and grip preservation."""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import sha, SOURCE_HASH, fit
from guard import P, RestGuard


def module(name, path):
    spec = importlib.util.spec_from_file_location(name,path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


preserve = module('asset_preserve_r8',HERE.parents[1]/'reference_workflow/checks/compare_preservation.py')
old = module('action_preserve_r8',HERE.parent/'rest_elbow_r7/audit.py')


def main():
    parser = argparse.ArgumentParser()
    for name in ('baseline','candidate','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--baseline-assets',type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(args.baseline)==SOURCE_HASH
    receipt=json.loads((args.candidate.parent/'fit.json').read_text())
    assert sha(args.candidate)==receipt['candidate_sha256']
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.baseline),load_ui=False,use_scripts=False)
    bpy.context.scene.frame_set(270)
    rig=bpy.data.objects['Templar']
    if args.baseline_assets:
        cache=json.loads(args.baseline_assets.read_text())
        assert cache['baseline_sha256']==sha(args.baseline),'Stale source asset cache'
        hashes=cache['protected_asset_hashes']
        assert set(hashes['meshes'])=={o.name for o in bpy.data.objects if o.type=='MESH'}
        assert set(hashes['materials'])=={m.name for m in bpy.data.materials}
        assert set(hashes['images'])=={i.name for i in bpy.data.images}
        limitations=cache['asset_coverage_limitations']
        rest=dict(name=rig.name,data_name=rig.data.name,
                  bones={b.name:dict(parent=b.parent.name if b.parent else None,matrix_local=preserve.matrix(b.matrix_local),
                                     length=b.length,use_deform=b.use_deform,inherit_scale=b.inherit_scale) for b in rig.data.bones},
                  native_rotation_modes={b.name:b.rotation_mode for b in rig.pose.bones})
    else:
        source,limitations=preserve.snapshot('Templar')
        hashes={category:{name:preserve.digest(payload) for name,payload in source[category].items()}
                for category in ('meshes','materials','images')}
        rest=source['rig']
    actions={a.name:old.action_signature(a) for a in bpy.data.actions}
    pose={b.name:(tuple(b.rotation_quaternion),tuple(b.location),tuple(b.scale)) for b in rig.pose.bones}
    baseline_guard=RestGuard(rig,receipt['r8_sword_axis'])
    baseline_guard.check_native()
    try:
        baseline_guard.check()
        raise AssertionError('Rejected R7 wrist passed')
    except ValueError as error:
        red=str(error)
    body=bpy.data.objects['Foot R1 | body']
    groups={g.index for g in body.vertex_groups if 'RightHand' in g.name}
    ids={v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in groups)>.999}
    bp,bf=fit.evaluated(body)
    edges={tuple(sorted((a,b))) for f in bf if set(f)<=ids for a,b in zip(f,f[1:]+f[:1])}
    assert ids and edges
    lengths={edge:(bp[edge[0]]-bp[edge[1]]).length for edge in edges}
    bpy.ops.wm.open_mainfile(filepath=str(args.candidate),load_ui=False,use_scripts=False)
    bpy.context.scene.frame_set(270)
    rig=bpy.data.objects['Templar']
    candidate,extra=preserve.snapshot('Templar')
    for category in hashes:
        assert {name:preserve.digest(payload) for name,payload in candidate[category].items()}==hashes[category],category+' changed'
    assert candidate['rig']==rest,'Rest/native modes changed'
    assert all(old.action_signature(bpy.data.actions[name])==signature for name,signature in actions.items()),'Original action changed'
    allowed={P+'Right'+part for part in ('Arm','ForeArm','Hand')}
    changed=[]
    for bone in rig.pose.bones:
        now=(tuple(bone.rotation_quaternion),tuple(bone.location),tuple(bone.scale))
        delta=max(abs(a-b) for x,y in zip(now,pose[bone.name]) for a,b in zip(x,y))
        assert bone.name in allowed or delta<1e-6,bone.name
        if delta>1e-6:
            changed.append(bone.name)
    assert set(changed)==allowed
    guard=RestGuard(rig,receipt['r8_sword_axis'])
    samples=[]
    for frame in (1,60.5,135,269.5,270):
        bpy.context.scene.frame_set(int(frame),subframe=frame%1)
        samples.append(dict(frame=frame,**guard.check()))
    hand=rig.pose.bones[P+'RightHand']
    negatives=[]
    for degrees in (-30,30):
        before=tuple(hand.rotation_quaternion)
        try:
            guard.attempt(lambda:setattr(hand,'rotation_quaternion',hand.rotation_quaternion @ Quaternion(Vector((0,1,0)),math.radians(degrees))))
            raise AssertionError('Stricter wrist negative passed')
        except ValueError as error:
            assert tuple(hand.rotation_quaternion)==before
            negatives.append(dict(degrees=degrees,rejected=True,reason=str(error),exact_rollback=True))
    cp,cf=fit.evaluated(bpy.data.objects['Foot R1 | body'])
    strain=max(abs((cp[a]-cp[b]).length/length-1) for (a,b),length in lengths.items() if length>1e-6)
    assert strain<.02
    garments={role:fit.evaluated(bpy.data.objects['R6 | fitted static '+role]) for role in ('cloak','mantle')}
    sword_garments={}
    for item in receipt['gear']:
        if item['bone']=='RightHand':
            points,faces=fit.evaluated(bpy.data.objects[item['object']])
            sword_garments[item['object']]={role:len(fit.crossings(points,faces,gp,gf)) for role,(gp,gf) in garments.items()}
    assert len(sword_garments)==4 and not any(value for row in sword_garments.values() for value in row.values())
    result=dict(baseline_sha256=sha(args.baseline),candidate_sha256=sha(args.candidate),
                baseline_asset_cache_sha256=sha(args.baseline_assets) if args.baseline_assets else None,
                protected_counts={k:len(v) for k,v in hashes.items()},protected_asset_hashes=hashes,
                protected_rest_bones=len(rig.data.bones),protected_action_curve_sets=len(actions),
                changed_pose_bones=changed,baseline_RED=red,native_elbow_profile=guard.native_profile(),
                constant_pose_samples=samples,wrist_roll_negative_tests=negatives,
                sword_garment_contacts=sword_garments,
                rigid_hand_region=dict(vertices=len(ids),edges=len(edges),max_edge_strain_from_r7=strain),
                asset_coverage_limitations=limitations+extra,
                limitations=['Static rest only; not clinical joint ROM, motion or all shields',
                             'Inherited frozen garment contacts still require cleanup; no new cloth bake or game installation'])
    (args.out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='protected_asset_hashes'}),flush=True)


if __name__=='__main__':
    main()
