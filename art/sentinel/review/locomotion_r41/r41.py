"""Scoped R40 correction: right running arm, upright walk and forward gaze."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
MEDIA=Path('D:/CodexArtReviews/sentinel_locomotion_r41');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
PREV=HERE.parent/'locomotion_r40'
sp=importlib.util.spec_from_file_location('r41_review_parent',PREV/'review.py');review=importlib.util.module_from_spec(sp);sp.loader.exec_module(review)
n=review.n;a=n.a
SOURCE=a.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Locomotion_R41.blend'
review.HERE=HERE;n.HERE=HERE;a.HERE=HERE;a.MEDIA=MEDIA;a.OUT=OUT;a.SOURCE=SOURCE;a.CANDIDATE=CANDIDATE
a.ACTIONS={kind:'Sentinel_'+kind.title()+'_R41' for kind in a.CLIPS}

def changed(sen,p,kind,advance=10,opening=30,outward=0):
    p=p.clone()
    if kind=='run':
        # Undo part of R40's excessive forward clearance bias, then open
        # the positive elbow hinge. Carry the entire original wrist/hand.
        p.rotate('upperarm_r',Quaternion(sen.chest_rot(p)@Vector((1,0,0)),math.radians(advance)))
        p.rotate('upperarm_r',Quaternion(sen.chest_front(p),math.radians(outward)))
        p.rotate('lowerarm_r',Quaternion(p.axis('upperarm_r',0),math.radians(-opening)))
    else:
        # Correct sagittal trunk pitch above the pelvis; preserve yaw,
        # lateral weight shift, hips and both complete leg chains.
        for iteration in range(5):
            forward=sen.chest_front(p);forward.z=0;forward.normalize()
            trunk=p.head('spine_03')-p.head('pelvis')
            pitch=math.atan2(trunk.dot(forward),trunk.z)
            axis=forward.cross(Vector((0,0,1))).normalized()
            for bone,weight in [('spine_01',.60),('spine_02',.25),('spine_03',.15)]:
                p.rotate(bone,Quaternion(axis,pitch*weight))
        basis=p.basis()
        for name in ('neck_01','Head'):basis[name]=Matrix(a.MOUNT['basis'][name])
        p=a.c.br.Pose(sen.rig).fk(basis)
    return p

def prepare():
    sen=a.setup();data=json.loads((PREV/'fitted.json').read_text());records={}
    for kind,rows in data['basis'].items():
        result=[];measure=[]
        for j,b in enumerate(rows):
            before=a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in b.items()});p=changed(sen,before,kind)
            result.append(p.basis());forward=sen.chest_front(p);forward.z=0;forward.normalize()
            trunk=p.head('spine_03')-p.head('pelvis');old=before.head('spine_03')-before.head('pelvis')
            protected=[name for name in b if (kind=='run' and name not in before.subtree('upperarm_r')) or (kind=='walk' and name not in before.subtree('spine_01'))]
            error=max(abs(p.m[name][i][k]-before.m[name][i][k]) for name in protected for i in range(4) for k in range(4))
            assert error<2e-5
            measure.append({'phase':j/64,'protected_world_matrix_error':error,'right_hand_drop_m':before.head('hand_r').z-p.head('hand_r').z,'right_elbow_deg':a.a.signed_bend(p),'source_trunk_pitch_deg':math.degrees(math.atan2(old.dot(forward),old.z)),'trunk_pitch_deg':math.degrees(math.atan2(trunk.dot(forward),trunk.z))})
        result[-1]=result[0];data['basis'][kind]=result;records[kind]=measure
    data['source_sha256']=a.c.shot.sha(SOURCE);a.write('fitted.json',data)
    fit=json.loads((PREV/'fit_metrics.json').read_text());a.write('fit_metrics.json',{kind:{key:value for key,value in r.items() if key in ('stride_m','plants')} for kind,r in fit.items()})
    a.write('scope_audit.json',{'source_sha256':a.c.shot.sha(SOURCE),'records':records,'scope':'Run: only right shoulder/elbow; preserve hand/wrist/fingers. Walk: spine sagittal pitch and original relaxed neck/head locals. Native hips/legs, pace, full R40 action and source assets protected.'})

def proof():
    sen=a.setup();root=a.m.prior.prior.source;root.OUT=OUT;data=json.loads((HERE/'fitted.json').read_text())['basis']
    first=a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in data['walk'][0].items()});front=sen.H.to_3x3()@sen.chest_front(first);zero=-90-math.degrees(math.atan2(front.y,front.x))
    for kind,rows in data.items():
        p=a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in rows[0].items()});f=a.frame(sen,p,kind,0)
        for label,angle in [('front',zero),('right',zero-90),('quarter',45)]:root.render(sen,f,'proof_'+kind+'_'+label,angle)

def rebake():
    """Replace only new R41 channels after the initial checkpoint build."""
    receipt=json.loads((HERE/'preservation.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));rig=bpy.data.objects[a.c.br.RIG]
    data=json.loads((HERE/'fitted.json').read_text())['basis']
    for kind,rows in data.items():
        action=bpy.data.actions[a.ACTIONS[kind]];times=1+np.arange(65)/64*a.DURATIONS[kind]*a.FPS
        for name in rows[0]:
            trs=[Matrix(row[name]).decompose() for row in rows];qs=[t[1].copy() for t in trs]
            for j in range(1,65):
                if qs[j-1].dot(qs[j])<0:qs[j].negate()
            for prop,values in [('location',[t[0] for t in trs]),('scale',[t[2] for t in trs]),('rotation_quaternion',qs)]:
                mode=receipt['native_modes'][name]
                if prop=='rotation_quaternion' and mode!='QUATERNION':prop='rotation_euler';values=[q.to_euler(mode) for q in qs]
                for index in range(len(values[0])):
                    curve=action.fcurves.find(f'pose.bones["{name}"].{prop}',index=index);assert curve and len(curve.keyframe_points)==65
                    curve.keyframe_points.foreach_set('co',np.column_stack([times,[value[index] for value in values]]).ravel());curve.update()
        action['review']='R41 author-requested scoped locomotion correction, pending author review'
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),compress=True,check_existing=False)
    receipt['candidate_sha256']=a.c.shot.sha(CANDIDATE);a.write('preservation.json',receipt)

def scope():
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));rig=bpy.data.objects[a.c.br.RIG];records={}
    for kind in ('walk','run'):
        allowed={'upperarm_r','lowerarm_r'} if kind=='run' else {'spine_01','spine_02','spine_03','neck_01','Head'}
        rows=[]
        for j in range(129):
            f=1+j/128*a.DURATIONS[kind]*a.FPS;samples=[]
            for version in ('R40','R41'):
                rig.animation_data.action=bpy.data.actions['Sentinel_'+kind.title()+'_'+version]
                bpy.context.scene.frame_set(math.floor(f),subframe=f-math.floor(f));bpy.context.view_layer.update()
                samples.append(({p.name:p.matrix_basis.copy() for p in rig.pose.bones},{p.name:p.matrix.copy() for p in rig.pose.bones}))
            old,current=samples
            local=max(abs(current[0][name][i][k]-old[0][name][i][k]) for name in old[0] if name not in allowed for i in range(4) for k in range(4))
            lower=max(abs(current[1][name][i][k]-old[1][name][i][k]) for name in ('pelvis','thigh_l','calf_l','foot_l','ball_l','thigh_r','calf_r','foot_r','ball_r') for i in range(4) for k in range(4))
            assert local<2e-5 and lower<2e-5
            rows.append({'phase':j/128,'protected_local_error':local,'protected_lower_body_world_error':lower})
        records[kind]={'samples':129,'allowed_local_joints':sorted(allowed),'protected_local_max_error':max(r['protected_local_error'] for r in rows),'protected_lower_body_max_error':max(r['protected_lower_body_world_error'] for r in rows),'rows':rows}
    a.write('native_scope.json',{'candidate_sha256':a.c.shot.sha(CANDIDATE),'actions':records,'coverage':'Saved R40 versus R41 at every key and midpoint: only named local controls may change; all original hand/wrist/finger locals and lower-body world matrices compared. Actual clearances checked separately.'})

def arm_probe():
    sen=a.setup();sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen)
    source=json.loads((PREV/'fitted.json').read_text())['basis']['run'];rows=[]
    for j,basis in enumerate(source):
        p=changed(sen,a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in basis.items()}),'run')
        sen.tt.rotation_euler.z=0;a.m.old.show(sen,a.frame(sen,p,'run',j))
        hits,contacts=a.a.totals(sen,sel,allowed,('r',));quiver=a.a.quiver_contacts(sen,sel,'r');rows.append({'phase':j/64,'body':hits,'quiver':quiver})
        if hits or quiver or j%16==0:print('## right arm probe',rows[-1],flush=True)
    a.write('arm_probe.json',{'source_sha256':a.c.shot.sha(SOURCE),'rows':rows,'passed':not sum(r['body']+r['quiver'] for r in rows),'scope':'Recipe key poses only, before native bake; final key/midpoint checks remain required.'})

def grid():
    sen=a.setup();sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);data=json.loads((PREV/'fitted.json').read_text())['basis']['run'];records=[]
    for advance,opening,outward in [(25,20,8),(25,20,16),(25,20,24),(15,30,0),(10,30,0),(0,35,0),(15,30,8),(15,30,16),(10,30,8),(10,30,16)]:
        rows=[]
        for j in (16,24,28,32,36,40):
            old=a.c.br.Pose(sen.rig).fk({name:Matrix(mat) for name,mat in data[j].items()});p=changed(sen,old,'run',advance,opening,outward)
            sen.tt.rotation_euler.z=0;a.m.old.show(sen,a.frame(sen,p,'run',j));hits,_=a.a.totals(sen,sel,allowed,('r',));quiver=a.a.quiver_contacts(sen,sel,'r')
            rows.append({'key':j,'body':hits,'quiver':quiver,'hand_drop':old.head('hand_r').z-p.head('hand_r').z})
        r={'advance':advance,'opening':opening,'outward':outward,'rows':rows,'failures':sum(x['body']+x['quiver'] for x in rows)};records.append(r);print('## grid',r,flush=True)
    a.write('grid_probe.json',{'records':records,'coverage':'Six known offending source phases; recipe hypotheses only, not final acceptance.'})

if __name__=='__main__':
    cmd=sys.argv[sys.argv.index('--')+1]
    if cmd=='run-clips':a.CLIPS={'run':a.CLIPS['run']};review.clips()
    else:{'prepare':prepare,'proof':proof,'build':n.build,'rebake':rebake,'fresh':n.fresh,'scope':scope,'arm-probe':arm_probe,'grid':grid,'audit':review.audit,'clips':review.clips}[cmd]()
