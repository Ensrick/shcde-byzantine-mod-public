"""Redistribute the valid narrow-elbow path by arm rotation distance, body included."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import WristGuard

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')
SOURCE=ROOT/'body_i/inspection_precloth.blend'
SOURCE_SHA='e1b143aa8ba6bf36c22c2437080c153601d9e9a0eb461728d31614f9599cc81e'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert sha(SOURCE)==SOURCE_SHA
    a.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(121)
    guard=WristGuard(rig)
    intervals=[]
    for start,end in ((141,153),(153,177)):
        clock=np.arange(start,end+.001,.25)
        arc=[0.]
        last=None
        for f in clock:
            frame(float(f))
            current=[rig.pose.bones[P+'Right'+n].rotation_quaternion.copy() for n in ('Arm','ForeArm','Hand')]
            if last is not None:
                distances=[min((x:=q.rotation_difference(r).angle),2*math.pi-x) for q,r in zip(current,last)]
                arc.append(arc[-1]+max(math.radians(.25),*distances))
            last=current
        intervals.append((start,end,clock,np.array(arc)))
    mapping=[]
    samples=[]
    for f in [1.,120.5,*np.arange(121,193.001,.25),241.]:
        source=float(f)
        for start,end,clock,arc in intervals:
            if start<=f<=end:
                source=float(np.interp((f-start)/(end-start)*arc[-1],arc,clock))
                break
        frame(source)
        guard.check()
        samples.append((float(f),pose(rig)))
        mapping.append(dict(frame=float(f),source=source))
    keys,previous={},{}
    for f,raw in samples:
        for name,values in raw.items():
            q=np.asarray(values['rotation'],dtype=np.float64)
            if name in previous and q@previous[name]<0:
                q=-q
            previous[name]=q.copy()
            for path,value in (('rotation_quaternion',q),('location',values['location']),('scale',values['scale'])):
                put(keys,f'pose.bones["{name}"].'+path,value,f)
    for action in bpy.data.actions:
        action.use_fake_user=True
    action=prior.ac.write_keys('Foot R32 K | coordinated extending thrust',rig,keys)
    scene.frame_start,scene.frame_end,scene.render.fps=121,193,30
    frame(121)
    original=json.loads(SOURCE.with_name('build.json').read_text())
    assert prior.limits(rig)==original['native_limits']
    target=a.out/'inspection_precloth.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    dump(a.out/'build.json',dict(original,candidate=str(target),candidate_sha256=sha(target),action=action.name,
        ready_pose=pose(rig),retime_source=str(SOURCE),retime_source_sha256=SOURCE_SHA,timewarp=mapping,
        timing_scope='Same body/step/arm path and total duration; whole equipped motion retimed together between fixed141/153/177 anchors.',
        author_status='PROPOSED coordinated narrow-elbow extending thrust; actual saved checks required'))
    print('R32 K SAVED',sha(target),flush=True)


if __name__=='__main__':
    main()
