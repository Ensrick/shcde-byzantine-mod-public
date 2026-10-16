"""Bake a separate native guarded cut; retain all source body/gear and old actions."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import *

def initial_row(rig,solver,controls,raw):
    a,b,c=[fit.position(rig,bone) for bone in (solver.up,solver.lo,solver.hand)]
    u,v=(b-a).normalized(),(c-b).normalized()
    hinge=u.cross(v).normalized()
    lower=(native.frame(hinge,v)@solver.guard.calibration['lower_calibration']).to_quaternion()
    old=fit.world(rig,solver.lo).to_quaternion()
    x,y=lower@Vector((1,0,0)),old@Vector((1,0,0))
    x=(x-v*x.dot(v)).normalized()
    y=(y-v*y.dot(v)).normalized()
    turn=math.degrees(math.atan2(v.dot(x.cross(y)),x.dot(y)))
    row=dict(score=0.,rotations=[raw[bone.name]['rotation'] for bone in solver.chain],
        elbow=list(b),target=list(c),turn=turn,clavicle_roll=0.)
    return annotate(row,a,c,a+controls['ready_elbow'],solver)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(parents=True,exist_ok=False)
    local=Path(__file__).resolve().parent
    dump(args.out/'recipe.json',dict(source=str(SOURCE),source_sha256=SOURCE_SHA,
        builder=Path(__file__).read_text(),controller=(local/'motion.py').read_text(),generated_solver=code))
    rig,guard,solver,controls,initial=setup()
    original=json.loads(SOURCE.with_name('build.json').read_text())
    original['source_asset_hashes']=compact_assets()
    original['source_pose']=initial
    original['native_limits']=prior.limits(rig)
    frame(START)
    fixed=initial_row(rig,solver,controls,initial)
    banks=[]
    step=.5
    for f in np.arange(START,END+.001,step):
        body_pose(rig,solver,controls,float(f))
        point,q,guide=target(float(f),controls,rig,solver)
        shoulder=fit.position(rig,solver.up)
        solver.elbow_drop=-(guide.z-shoulder.z)
        rows=[annotate(row,shoulder,point,guide,solver) for row in solver.choices(point,q)]
        rows=sorted(rows,key=lambda row:row['score'])[:512]
        if f==START or f==END: rows=[fixed.copy()]
        dump(args.out/'progress.json',dict(frame=float(f),candidates=len(rows),diagnostic=solver.counts))
        assert rows,('No guarded overhead pose',float(f),list(point))
        banks.append(rows)
        if f%4==1: print('OVERHEAD BANK',float(f),len(rows),flush=True)
    dump(args.out/'banks.json',dict(source_sha256=SOURCE_SHA,step=step,banks=banks))
    selected=continuous_path(banks,step)
    keys,previous={},{}
    mapping,feet,samples=[],[],[]
    for f in np.arange(START,END+.001,.25):
        f=float(f)
        body_pose(rig,solver,controls,f)
        feet.append(dict(frame=f,source=source_clock(f),positions={side:list(fit.position(rig,rig.pose.bones[P+side+'Foot'])) for side in ('Right','Left')}))
        if f==START or f==END:
            for bone in solver.chain:
                bone.rotation_quaternion=initial[bone.name]['rotation']
            fit.update()
            sample=dict(frame=f,source=source_clock(f),anatomy=guard.check())
        else:
            sample=arm_at(rig,solver,controls,f,selected,step)
        samples.append(sample)
        mapping.append(dict(frame=f,source=source_clock(f)))
        for bone in rig.pose.bones:
            q=np.array(bone.rotation_quaternion,dtype=np.float64)
            if bone.name in previous and q@previous[bone.name]<0: q=-q
            previous[bone.name]=q.copy()
            for prop,value in (('rotation_quaternion',q),('location',bone.location),('scale',bone.scale)):
                put(keys,f'pose.bones["{bone.name}"].'+prop,value,f)
        if f%4==1: print('OVERHEAD BAKE',f,flush=True)
    for action in bpy.data.actions: action.use_fake_user=True
    action=prior.ac.write_keys('Foot R36 | overhead cut, supported shield and ready recovery',rig,keys)
    scene=bpy.context.scene
    scene.frame_start,scene.frame_end,scene.render.fps=int(START),int(END),30
    frame(START)
    assert prior.limits(rig)==original['native_limits']
    scene['r36_scope']='Separate body-only overhead candidate; no fresh garment physics or game approval.'
    bpy.context.preferences.filepaths.save_version=0
    saved=args.out/'inspection_precloth.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True)
    original.update(candidate=str(saved),candidate_sha256=sha(saved),source=str(SOURCE),source_sha256=SOURCE_SHA,
        action=action.name,start=START,end=END,fps=30,timewarp=mapping,expected_feet=feet,samples=samples,
        body_changes=['RightShoulder'],body_location_changes=[],bake_step=.25,search_step=step,
        anatomical_bounds_unchanged=True,style_search='Raised elbow permitted for overhead; original native hinge/twist/wrist/socket/finger guards unchanged.',
        author_status='PROPOSED overhead body candidate; complete saved audit and six-view author review required',
        limitations=['Body/feet/left shield arm retimed from approved R35, not a direct human donor transfer.',
            'Reference-informed adult weapon arc; all grip attachments/fingers unchanged.',
            'No garments, variants, runtime mapping, sprite export or game installation.'])
    dump(args.out/'build.json',original)
    print('OVERHEAD SAVED',original['candidate_sha256'],flush=True)

if __name__=='__main__': main()
