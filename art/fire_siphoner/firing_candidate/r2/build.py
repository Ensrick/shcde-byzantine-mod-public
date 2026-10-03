"""Whole-leg frame fitting on the accepted complete firing action, plus aim variants.

Immutable original actions/models/fingers. All new actions remain separate.
"""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
sys.path[:0]=[str(UNIT/'transition_cloth_r1'),str(UNIT/'finish_r1')]
from motion_common import Motion,b1,cc,ac,ec,smooth
import finish_common,preserve
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((UNIT/'finish_r1/final_receipt.json').read_text())
assert sha(bpy.data.filepath)==r['candidate_sha256']
protected=preserve.manifest();m=Motion();pairs=dict(r['pairs']);reports={}

def plane_frame(normal,direction):
    y=direction.normalized();x=(normal-y*normal.dot(y)).normalized()
    return Matrix((x,y,x.cross(y))).transposed()

def endpoint(label):
    finish_common.pose(r,label,1);bpy.context.view_layer.update();a=m.snapshot();a['bias']={}
    for s in 'lr':
        upper,lower,foot=[m.rig.pose.bones[n+'_'+s] for n in ('thigh','calf','foot')]
        du=(lower.head-upper.head).normalized();dl=(foot.head-lower.head).normalized()
        normal=du.cross(dl).normalized();assert normal.length>.9
        a['bias'][s]={n:plane_frame(normal,d).inverted()@pb.matrix.to_3x3().normalized()
                      for n,d,pb in [('thigh',du,upper),('calf',dl,lower)]}
    return a

def fit_leg(a,b,s,target,progress):
    rig=m.rig;th,ca,fo=[rig.pose.bones[n+'_'+s] for n in ('thigh','calf','foot')]
    root=th.head.copy();upper=(ca.head-th.head).length;lower=(fo.head-ca.head).length
    end=rig.matrix_world.inverted()@target;reach=end-root;distance=reach.length
    assert distance<upper+lower+.006,(s,'reach',distance,upper+lower)
    distance=min(distance,upper+lower-.00005);u=reach.normalized()
    # Bend plane and bone axial frames share the *foot's* phase, not a global
    # torso blend. This keeps planted feet/knees from twisting independently.
    pole=a['knee_poles'][s].lerp(b['knee_poles'][s],progress)
    bend=pole-u*pole.dot(u);assert bend.length>.1
    bend.normalize();along=(upper*upper+distance*distance-lower*lower)/(2*distance)
    k=root+u*along+bend*math.sqrt(max(0.,upper*upper-along*along))
    e=root+u*distance;du=(k-root).normalized();dl=(e-k).normalized();normal=du.cross(dl).normalized()
    for n,pos,d in [('thigh',root,du),('calf',k,dl)]:
        bias=a['bias'][s][n].to_quaternion().slerp(b['bias'][s][n].to_quaternion(),progress).to_matrix()
        rig.pose.bones[n+'_'+s].matrix=Matrix.Translation(pos)@(plane_frame(normal,d)@bias).to_4x4()
        bpy.context.view_layer.update()
    fo.matrix=Matrix.Translation(fo.head.copy())@a['feet'][s]['rot'].slerp(b['feet'][s]['rot'],progress).to_matrix().to_4x4()
    bpy.context.view_layer.update()
    return (rig.matrix_world@fo.head-target).length

for start,finish,count in [('rest','ready',49),('rest','aim',49),('ready','aim',25)]:
    a,b=endpoint(start),endpoint(finish);label=start+'_to_'+finish;spec=r['pairs'][label]
    poses=[];mounts=[];rows=[]
    for i in range(count):
        t=i/(count-1);source_frame=spec['range'][0]+t*(spec['range'][1]-spec['range'][0])
        finish_common.pose(r,label,source_frame);original=b1.capture(m.rig)
        world=m.prop.matrix_world.copy();basis=m.prop.matrix_basis.copy();foot_rows={}
        if i not in (0,count-1):
            # Preserve the accepted full-body weight shift and actual sole
            # trajectory. Advancing a landing independently of the pelvis made
            # the left chain unreachable; changing the hip would also move both
            # calibrated grips. Only coordinate the hinge/roll with each step.
            source_feet={s:m.rig.matrix_world@m.rig.pose.bones['foot_'+s].head.copy() for s in 'lr'}
            for s,window in [('l',(.06,.50)),('r',(.50,.94))]:
                delta=(b['feet'][s]['point']-a['feet'][s]['point']).xy.length
                progress=smooth((t-window[0])/(window[1]-window[0])) if delta>.025 else smooth(t)
                target=source_feet[s]
                error=fit_leg(a,b,s,target,progress)
                foot_rows[s]={'progress':progress,'target':list(target),'error_mm':error*1000,
                              'sole':b1.sole_min(m.ctx,s)}
                assert error<.006,(label,i,s,foot_rows[s])
        fitted=b1.capture(m.rig)
        assert all(fitted[n]==original[n] for n in original if n not in {n+'_'+s for s in 'lr' for n in ('thigh','calf','foot')}),('non-leg changed',label,i)
        assert max(abs(x-y) for ra,rb in zip(world,m.prop.matrix_world) for x,y in zip(ra,rb))<1e-6
        poses.append(fitted);mounts.append(basis);rows.append({'frame':i+1,'feet':foot_rows})
    pair=m.write('FS_Firing_Step_'+label.title()+'_R2',poses,mounts,spec['fps'])
    pair['plume']=spec['plume'];pair['plume_reuse']='Upper body/head/prop exactly preserved; only leg skin is changed, remote from plume.'
    pairs[label]=pair;reports[label]=rows
    reverse=finish+'_to_'+start;spec=r['pairs'][reverse]
    pair=m.write('FS_Firing_Step_'+reverse.title()+'_R2',list(reversed(poses)),list(reversed(mounts)),spec['fps'])
    pair['plume']=spec['plume'];pair['plume_reuse']='Exact reverse of corrected full action; original reverse upper body retained.'
    pairs[reverse]=pair
    print('FITTED FULL LEG JOIN',label,flush=True)

# Solve both hands around fixed real grips. Larger angles remain a candidate;
# reject reach/contact failures rather than stretch arms or alter fingers.
targets={};failed=[];a=endpoint('aim')
axis=a['world'].to_3x3().col[2].normalized();side=axis.cross(Vector((0,0,1))).normalized()
for name,degrees in [('low',-18.),('high',18.)]:
    fits=[]
    for pivot_name in ('middle','rear'):
        pivot=a['world']@((cc.GRIPS['r']+cc.GRIPS['l'])*.5 if pivot_name=='middle' else cc.GRIPS['r'])
        q=Quaternion(side,math.radians(degrees));world=Matrix.Translation(pivot)@q.to_matrix().to_4x4()@Matrix.Translation(-pivot)@a['world']
        for fraction in (1.,.75,.5,0.):
            palms={s:Quaternion(side,math.radians(degrees*fraction)).to_matrix()@a['palms'][s] for s in 'lr'}
            pose,report=m.arms(a['pose'],world,palms,a['poles'],a['refs'],limit=20.)
            if pose is None or any(report.get('contacts',{}).values()):
                failed.append({'variant':name,'pivot':pivot_name,'fraction':fraction,'report':report});continue
            score=max(min(math.degrees(a['pose'][n][0].rotation_difference(pose[n][0]).angle),
                          360-math.degrees(a['pose'][n][0].rotation_difference(pose[n][0]).angle))
                      for s in 'lr' for n in b1.ARMS[s])
            fits.append((score+2*(1-fraction),{'pose':pose,'basis':m.prop.matrix_basis.copy(),'report':report,
                         'pivot':pivot_name,'palm_fraction':fraction,'pitch_delta_deg':degrees}))
    assert fits,(name,'No safe wider aiming pose',failed)
    targets[name]=min(fits,key=lambda row:row[0])[1]
    pair=m.write('FS_Firing_Aim_'+name.title()+'_R2',[targets[name]['pose']],[targets[name]['basis']])
    pair['plume']=r['pairs']['aim']['plume'];pairs['aim_'+name]=pair
    print('WIDER AIM',name,degrees,targets[name]['pivot'],targets[name]['palm_fraction'],flush=True)

# Refit full raise/return curves with progressively applied pitch, preserving
# the newly fitted legs. Includes both rest and ready origins, and recovery.
for variant,target in targets.items():
    b1.apply_pose(m.ctx,target['pose']);m.prop.animation_data_clear();m.prop.matrix_basis=target['basis'];bpy.context.view_layer.update()
    hold=m.snapshot()
    for source in ('rest_to_aim','ready_to_aim','aim_to_rest','aim_to_ready'):
        spec=pairs[source];poses=[];mounts=[];rows=[];previous=None
        for frame in range(1,spec['range'][1]+1):
            a=m.sample(spec['body'],spec['prop'],frame);t=(frame-1)/(spec['range'][1]-1)
            weight=smooth((t-.65)/.35) if source.endswith('_to_aim') else smooth((.35-t)/.35)
            if weight<1e-8:pose=a['pose'];report={'grips':a['grip_diagnostics'],'contacts':{}}
            else:
                axis=a['world'].to_3x3().col[2].normalized();side=axis.cross(Vector((0,0,1))).normalized()
                pivot=a['world']@((cc.GRIPS['r']+cc.GRIPS['l'])*.5 if target['pivot']=='middle' else cc.GRIPS['r'])
                q=Quaternion(side,math.radians(target['pitch_delta_deg']*weight))
                world=Matrix.Translation(pivot)@q.to_matrix().to_4x4()@Matrix.Translation(-pivot)@a['world']
                palms={s:Quaternion(side,math.radians(target['pitch_delta_deg']*weight*target['palm_fraction'])).to_matrix()@a['palms'][s] for s in 'lr'}
                refs={s:{n:a['refs'][s][n].to_quaternion().slerp(hold['refs'][s][n].to_quaternion(),weight).to_matrix() for n in ('upperarm','lowerarm')} for s in 'lr'}
                pose,report=m.arms(a['pose'],world,palms,a['poles'],refs,previous,limit=20.)
                assert pose is not None and not any(report['contacts'].values()),(variant,source,frame,report)
                if weight>1-1e-8:
                    pose=target['pose'];b1.apply_pose(m.ctx,pose);m.prop.animation_data_clear();m.prop.matrix_basis=target['basis'];bpy.context.view_layer.update()
                    report={'grips':cc.measurements(m.rig,m.prop),'contacts':ec.contacts(cc,m.prop),'exact_hold_endpoint':True}
                    assert not any(report['contacts'].values())
            poses.append(pose);mounts.append(m.prop.matrix_basis.copy());rows.append({'frame':frame,'report':report})
            previous={s:{n:m.rig.pose.bones[n+'_'+s].matrix.to_3x3().normalized().copy() for n in ('upperarm','lowerarm')} for s in 'lr'}
        label=source.replace('aim','aim_'+variant);pair=m.write('FS_Firing_'+label.title()+'_R2',poses,mounts,spec['fps'])
        pair['plume']=r['pairs'][source]['plume'];pairs[label]=pair;reports[label]=rows
        print('WIDER AIM COMPLETE JOIN',label,flush=True)

preserved=preserve.check(protected);rest=pairs['rest']
ac.play(m.rig,bpy.data.actions[rest['body']]);ac.play(m.prop,bpy.data.actions[rest['prop']]);m.scene.frame_set(1)
path=HERE/'fire_siphoner_firing_r2.blend';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
out={**r,'source':r['candidate'],'source_sha256':r['candidate_sha256'],'candidate':str(path),
     'candidate_sha256':sha(path),'pairs':pairs,'preserved':preserved,'reports':reports,
     'aim_variants':{k:{n:v for n,v in value.items() if n not in ('pose','basis')} for k,value in targets.items()},
     'rejected_aim_probes':failed,'author_review':'pending','installed':False,
     'scope':'Six leg-corrected raise/return joins; low/high holds and eight full joins. Appearance/fingers/original actions protected.',
     'plume_limits':'Original head/torso travel preserved. Changed arms/legs need fresh sampled plume clearance, not automatic physics certification.'}
(HERE/'receipt.json').write_text(json.dumps(out,indent=2)+'\n');print('CANDIDATE SAVED',sha(path),flush=True)
