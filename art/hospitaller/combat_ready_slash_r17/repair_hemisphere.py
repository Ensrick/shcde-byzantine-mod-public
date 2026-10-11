"""Repair only quaternion signs in a copied native action; keep integer poses."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
from build_r17 import AUTHORED


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    build=json.loads(a.source.with_name('build.json').read_text())
    assert sha(a.source)==build['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    old=rig.animation_data.action
    old.use_fake_user=True
    new=old.copy()
    new.name='Foot R17B | hemisphere-continuous guard, cut and recovery'
    bag=prior.ac.channelbag(new,new.slots[0])
    changes=[]
    for n in sorted(AUTHORED):
        curves=sorted([c for c in bag.fcurves if c.data_path==f'pose.bones["{n}"].rotation_quaternion'],key=lambda c:c.array_index)
        assert len(curves)==4
        previous=None
        changed=0
        for i in range(len(curves[0].keyframe_points)):
            points=[c.keyframe_points[i] for c in curves]
            assert len({k.co.x for k in points})==1 and all(k.interpolation=='LINEAR' for k in points)
            q=Quaternion([k.co.y for k in points])
            if previous is not None and q.dot(previous)<0:
                q.negate()
                for k in points:
                    k.co.y*=-1
                    k.handle_left.y*=-1
                    k.handle_right.y*=-1
                changed+=1
            previous=q
        for c in curves:
            c.update()
        changes.append(dict(bone=n,sign_only_keys=changed))
    maximum=0
    for f in range(build['start'],build['end']+1):
        prior.ac.play(rig,old)
        frame(f)
        before={n:rig.pose.bones[n].matrix.copy() for n in AUTHORED}
        prior.ac.play(rig,new)
        frame(f)
        maximum=max(maximum,max(float(np.max(np.abs(np.array(rig.pose.bones[n].matrix)-np.array(before[n])))) for n in AUTHORED))
    assert maximum<2e-6, maximum
    frame(build['start'])
    bpy.context.preferences.filepaths.save_version=0
    target=a.out/'inspection_precloth.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    build.update(candidate=str(target),candidate_sha256=sha(target),action=new.name,
        hemisphere_repair=dict(source=str(a.source),sha256=sha(a.source),changes=changes,
            integer_frames_checked=build['end']-build['start']+1,maximum_integer_matrix_error=maximum))
    dump(a.out/'build.json',build)
    print('SIGN-ONLY SAVED; INTEGER POSES PRESERVED',maximum,flush=True)


if __name__=='__main__':
    main()
