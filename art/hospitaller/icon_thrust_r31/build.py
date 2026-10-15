"""Exact fixed-length hand-target/blade-axis fit with the protected native grip."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat_ready_slash_r17'))
from common_r17 import *
from build_r17 import Guard

ROOT=Path('D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015')
SOURCE=ROOT/'body_b/inspection_precloth.blend'
SOURCE_SHA='7800d7a6e3a2237432783759e25be43da9af3db8d963f4a5882e800abfdb15e7'
START,END=121,193


def envelope(f):
    return smooth((f-133)/8)*smooth((181-f)/16)


class StraightArm:
    def __init__(self,rig,guard):
        self.rig,self.guard=rig,guard
        self.up,self.lo,self.hand=[rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm','Hand')]
        a,b,c=[fit.position(rig,b) for b in (self.up,self.lo,self.hand)]
        self.l1,self.l2=(b-a).length,(c-b).length
        q=fit.world(rig,self.lo).to_quaternion()
        self.local_fore=q.inverted()@(c-b).normalized()
        blade,grip=[fit.evaluated(bpy.data.objects[n])[0] for n in SWORD[:2]]
        d=(sum(blade,Vector())/len(blade)-sum(grip,Vector())/len(grip)).normalized()
        self.local_blade=q.inverted()@d
        self.local_frame=native.frame(self.local_fore.cross(self.local_blade).normalized(),self.local_fore)
        self.cosine=self.local_fore.dot(self.local_blade)
        self.previous={b.name:b.rotation_quaternion.copy() for b in (self.up,self.lo)}

    def solve(self,target,direction):
        a=fit.position(self.rig,self.up)
        r=target-a
        d=direction.normalized()
        perp=r-d*r.dot(d)
        assert perp.length_squared>1e-8,'Target plane degenerates'
        along=(r.length_squared+self.l2*self.l2-self.l1*self.l1)/(2*self.l2)
        v0=d*self.cosine+perp*((along-self.cosine*r.dot(d))/perp.length_squared)
        radius2=1-v0.length_squared
        assert radius2>=-1e-6,('Fixed grip cannot reach requested hand/blade target',radius2)
        tangent=d.cross(perp).normalized()*math.sqrt(max(0,radius2))
        source=pose(self.rig)
        valid=[]
        errors=[]
        for sign in (1,-1):
            restore(self.rig,source)
            v=v0+sign*tangent
            u=(r-self.l2*v)/self.l1
            assert abs(u.length-1)<1e-4 and abs(v.length-1)<1e-4
            hinge=u.cross(v).normalized()
            uq=(native.frame(hinge,u.normalized())@self.guard.calibration['upper_calibration']).to_quaternion()
            lq=(native.frame(v.cross(d).normalized(),v.normalized())@self.local_frame.inverted()).to_quaternion()
            fit.set_rotation(self.rig,self.up,uq)
            fit.set_rotation(self.rig,self.lo,lq)
            try:
                anatomy=self.guard.check()
                error=(fit.position(self.rig,self.hand)-target).length
                actual_d=fit.world(self.rig,self.lo).to_quaternion()@self.local_blade
                assert error<2e-5 and (actual_d-d).length<2e-5
                qs={b.name:b.rotation_quaternion.copy() for b in (self.up,self.lo)}
                changes=[min((x:=q.rotation_difference(self.previous[n]).angle),2*math.pi-x) for n,q in qs.items()]
                valid.append((sum(changes),max(changes),qs,anatomy,error,sign))
            except Exception as failure:
                errors.append(str(failure))
        restore(self.rig,source)
        assert valid,('Both exact branches fail original native guard',errors)
        _,step,qs,anatomy,error,sign=min(valid,key=lambda v:v[0])
        for n,q in qs.items():
            self.rig.pose.bones[n].rotation_quaternion=q
        fit.update()
        self.previous={n:q.copy() for n,q in qs.items()}
        self.guard.check()
        return dict(target=list(target),actual=list(fit.position(self.rig,self.hand)),
                    endpoint_error=error,branch=sign,step_degrees=math.degrees(step),anatomy=anatomy)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--strength',type=float,default=1.)
    p.add_argument('--probe',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert 0<args.strength<=1
    assert sha(SOURCE)==SOURCE_SHA
    original_build=json.loads(SOURCE.with_name('build.json').read_text())
    args.out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene,rig=bpy.context.scene,bpy.data.objects['Templar']
    frame(START)
    for name in SWORD:
        bpy.data.objects[name].hide_set(False)
        bpy.data.objects[name].hide_viewport=False
    guard=Guard(rig)
    solver=StraightArm(rig,guard)
    frame(141)
    anchor=fit.position(rig,solver.hand).x
    baseline=[]
    times=list(range(START,END+1,2)) if args.probe else [1.,120.5,*np.arange(START,END+.001,.25),241.]
    for f in times:
        frame(float(f))
        baseline.append((float(f),pose(rig),fit.position(rig,solver.hand).copy(),
                         (fit.world(rig,solver.lo).to_quaternion()@solver.local_blade).normalized()))
    results=[]
    strengths=(1.,.75,.5,.25) if args.probe else (args.strength,)
    for strength in strengths:
        frame(START)
        solver.previous={b.name:b.rotation_quaternion.copy() for b in (solver.up,solver.lo)}
        records,keys,previous=[],{},{}
        failed=None
        for f,source,c,d in baseline:
            restore(rig,source)
            target=c.copy()
            target.x+=(anchor-c.x)*envelope(f)*strength
            try:
                metric=solver.solve(target,d)
            except Exception as error:
                failed=dict(frame=f,error=str(error),target=list(target))
                break
            for b in rig.pose.bones:
                q=np.asarray(b.rotation_quaternion,dtype=np.float64)
                if b.name in previous and q@previous[b.name]<0:
                    q=-q
                previous[b.name]=q.copy()
                for path,value in (('rotation_quaternion',q),('location',b.location),('scale',b.scale)):
                    put(keys,f'pose.bones["{b.name}"].'+path,value,f)
            records.append(dict(frame=f,source_hand=list(c),correction=envelope(f)*strength,**metric))
        results.append(dict(strength=strength,anchor_x=anchor,samples=records,failure=failed))
        if not args.probe:
            dump(args.out/'fit.json',results[-1])
            assert failed is None,failed
            for action in bpy.data.actions:
                action.use_fake_user=True
            action=prior.ac.write_keys('Foot R31 | straight thrust | unchanged grip',rig,keys)
            scene.frame_start,scene.frame_end,scene.render.fps=START,END,30
            frame(START)
            assert prior.limits(rig)==original_build['native_limits']
            target=args.out/'inspection_precloth.blend'
            bpy.context.preferences.filepaths.save_version=0
            bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
            build=dict(original_build,candidate=str(target),candidate_sha256=sha(target),
                source=str(SOURCE),source_sha256=SOURCE_SHA,action=action.name,
                ready_pose=pose(rig),samples=records,straight_anchor_x=anchor,straight_strength=strength,
                author_status='PROPOSED body-only straightened thrust; original grip retained',
                limitations=['R30 unchanged except native right upper/forearm rotations; source hand path adapted.',
                    'Actual equipped/native audits and complete native review still required; no cloth or game.'])
            dump(args.out/'build.json',build)
    dump(args.out/'report.json',dict(source_sha256=SOURCE_SHA,probe=args.probe,results=results))
    print([(r['strength'],len(r['samples']),r['failure']) for r in results],flush=True)


if __name__=='__main__':
    main()
