"""Separate guarded whole-arm bank, source stepping body and original equipment."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arm_drive import *


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True,exist_ok=False)
    local=Path(__file__).resolve().parent
    dump(a.out/'recipe.json',dict(source=str(SOURCE),source_sha256=SOURCE_SHA,
        scripts={name:(local/name).read_text() for name in ('build.py','arm_drive.py','coherent.py')}))
    rig,guard,solver,controls,initial=setup()
    original=json.loads(SOURCE.with_name('build.json').read_text())
    original['source_asset_hashes']=compact_assets()
    original['source_pose']=initial
    original['native_limits']=prior.limits(rig)
    dump(a.out/'source_baseline.json',original)
    banks=[]
    step=.25
    fixed=dict(score=0.,rotations=[initial[bone.name]['rotation'] for bone in solver.chain])
    for f in np.arange(START,END+.001,step):
        body_pose(rig,solver,controls,float(f))
        shoulder,u,q=arm_controls(rig,solver,controls,float(f))
        rows=choices(solver,shoulder,u,q)
        if f in (START,END): rows=[fixed]
        dump(a.out/'progress.json',dict(frame=float(f),candidates=len(rows),diagnostic=solver.counts))
        assert rows,('No native whole-arm pose',float(f),list(u))
        banks.append(rows)
        if f%4==1: print('ARM BANK',float(f),len(rows),flush=True)
    dump(a.out/'banks.json',dict(step=step,banks=banks))
    selected=continuous_path(banks,step)
    keys,previous={},{}
    feet,mapping,samples=[],[],[]
    for f,row in zip(np.arange(START,END+.001,step),selected):
        f=float(f)
        body_pose(rig,solver,controls,f)
        feet.append(dict(frame=f,source=source_clock(f),positions={side:list(fit.position(rig,rig.pose.bones[P+side+'Foot'])) for side in ('Right','Left')}))
        for bone,q in zip(solver.chain,row['rotations']): bone.rotation_quaternion=q
        fit.update()
        m=guard.check()
        samples.append(dict(frame=f,anatomy=m))
        mapping.append(dict(frame=f,source=source_clock(f)))
        for bone in rig.pose.bones:
            q=np.array(bone.rotation_quaternion,dtype=np.float64)
            if bone.name in previous and q@previous[bone.name]<0: q=-q
            previous[bone.name]=q.copy()
            for prop,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                put(keys,f'pose.bones["{bone.name}"].'+prop,value,f)
        if f%4==1: print('ARM BAKE',f,flush=True)
    for action in bpy.data.actions: action.use_fake_user=True
    action=prior.ac.write_keys('Foot R37 | whole-arm overhead cut and ready recovery',rig,keys)
    scene=bpy.context.scene
    scene.frame_start,scene.frame_end,scene.render.fps=int(START),int(END),30
    frame(START)
    assert prior.limits(rig)==original['native_limits']
    scene['r37_scope']='Whole-arm overhead body review only; no fresh garment physics or export.'
    bpy.context.preferences.filepaths.save_version=0
    saved=a.out/'inspection_precloth.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True)
    original.update(candidate=str(saved),candidate_sha256=sha(saved),source=str(SOURCE),source_sha256=SOURCE_SHA,
        action=action.name,start=START,end=END,fps=30,timewarp=mapping,expected_feet=feet,samples=samples,
        body_changes=['RightShoulder'],body_location_changes=[],bake_step=step,search_step=step,
        anatomical_bounds_unchanged=True,author_status='PROPOSED whole-arm body candidate',
        limitations=['R35 body/feet/left shield arm retimed; new shoulder-led upper-arm controls, not donor fidelity.',
            'Original physical grip, fingers and equipment unchanged.',
            'No garments, other variants, sprite exports, runtime or game installation.'])
    dump(a.out/'build.json',original)
    print('WHOLE ARM SAVED',original['candidate_sha256'],flush=True)


if __name__=='__main__': main()
