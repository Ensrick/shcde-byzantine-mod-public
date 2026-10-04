"""Disposable rest-aware human locomotion transfer and current bow carry."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
MEDIA=Path('D:/CodexArtReviews/sentinel_locomotion_r40');OUT=MEDIA/'out';OUT.mkdir(parents=True,exist_ok=True)
def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);return mod
a=module('r40_checkpoint',HERE.parent/'alert_elbow_open_r39/r39.py');pk=a.pk;m=a.m;c=a.c;v=a.v
ac=module('r40_retarget',ROOT/'art/tools/anim_cookbook.py')
SOURCE=a.CANDIDATE;CANDIDATE=MEDIA/'Sentinel_Locomotion_R40.blend';DONOR=ROOT/'art/shared_humanoid/assets/UAL1_Standard.glb'
FPS=30;COUNT=65;CLIPS={'walk':'Walk_Loop','run':'Sprint_Loop'};DURATIONS={'walk':1.2,'run':.96};ACTIONS={k:'Sentinel_'+k.title()+'_R40' for k in CLIPS}
MOUNT=json.loads((HERE.parent/'alert_elbow_open_r39/alert_base.json').read_text())
_mesh_cache={};_evaluated=v.c.evaluated
def cached_mesh(sen,name):
    if name not in _mesh_cache:_mesh_cache[name]=_evaluated(sen,name)
    co,tr,w=_mesh_cache[name]
    return [x.copy() for x in co],tr,w
v.c.evaluated=cached_mesh
def write(name,data):(HERE/name).write_text(json.dumps(c.shot.plain(data),indent=2)+'\n',encoding='utf-8')
def setup(candidate=False):
    a.old.HERE=HERE.parent/'alert_elbow_open_r39';a.old.SOURCE=CANDIDATE if candidate else SOURCE;a.old.CANDIDATE=CANDIDATE;a.old.OUT=OUT
    sen=a.old.setup(False);apply=sen.apply
    def update(pose):
        _mesh_cache.clear();return apply(pose)
    sen.apply=update;return sen
def frame(sen,p,kind,j):
    bow=p.m['hand_l']@Matrix(MOUNT['bow_mount'])
    return {'pose':p,'bow':bow,'nock':bow@Vector(MOUNT['rest_nock']),'arrow':None,'source_phase':j*32/(COUNT-1),'phase':j+1,'time_s':j/(COUNT-1)*DURATIONS[kind]}
def boots(sen):
    selected={}
    for obj in sen.body:
        if obj.type!='MESH' or not obj.vertex_groups:continue
        co,tr,weights=v.c.evaluated(sen,obj.name)
        for side in 'lr':
            ids=[i for i,w in enumerate(weights) if sum(q for n,q in w.items() if n in ('foot_'+side,'ball_'+side))>.85]
            if ids:selected[(obj.name,side)]=ids
    assert all(sum(len(ids) for (n,s),ids in selected.items() if s==side)>10 for side in 'lr')
    return selected
def sole(sen,selected):
    result={s:float('inf') for s in 'lr'}
    for (n,s),ids in selected.items():
        co,_,_=v.c.evaluated(sen,n);result[s]=min(result[s],min((sen.H@co[i]).z for i in ids))
    return result
def extract():
    sen=setup();rig=sen.rig;original_modes={p.name:p.rotation_mode for p in rig.pose.bones}
    before=set(bpy.data.objects);before_actions=set(bpy.data.actions);bpy.context.scene.render.fps=60
    bpy.ops.import_scene.gltf(filepath=str(DONOR));src=next(o for o in set(bpy.data.objects)-before if o.type=='ARMATURE')
    for obj in set(bpy.data.objects)-before:
        if obj.type=='MESH':obj.hide_render=True;obj.hide_viewport=True
    actions={x.name.split('.')[0]:x for x in set(bpy.data.actions)-before_actions}
    result={};metrics={};base={n:Matrix(x) for n,x in MOUNT['basis'].items()}
    selected=boots(sen)
    for kind,clip in CLIPS.items():
        donor=actions[clip];ac.play(src,donor);lo,hi=donor.frame_range
        # Native donor integer frames, followed by fractional sampling on the transfer.
        for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
        temp=ac.retarget_action(src,rig,range(math.floor(lo),math.ceil(hi)+1),'R40_RAW_'+kind)
        ac.play(rig,temp);raw=[]
        for j in range(COUNT):
            f=lo+(hi-lo)*j/(COUNT-1);bpy.context.scene.frame_set(math.floor(f),subframe=f-math.floor(f));bpy.context.view_layer.update()
            raw.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
        # Close measured endpoint residual without replacing source phasing.
        closed=[]
        for j,basis in enumerate(raw):
            u=j/(COUNT-1);weight=u*u*u*(u*(u*6-15)+10);fitted={}
            for n,mat in basis.items():
                loc,q,scale=mat.decompose();l0,q0,s0=raw[0][n].decompose();le,qe,se=raw[-1][n].decompose()
                q=q@Quaternion().slerp((q0.inverted()@qe).inverted(),weight);loc-=weight*(le-l0)
                fitted[n]=Matrix.LocRotScale(loc,q,Vector((1,1,1)))
            closed.append(fitted)
        rows=[];record=[]
        # Low carry comes from the accepted anatomy. Cyclic shoulder swing is
        # the original donor's X rotation around its cycle-average pose.
        refs={n:closed[0][n].to_quaternion() for n in ('upperarm_l','upperarm_r')}
        deltas={n:[(refs[n].inverted()@b[n].to_quaternion()).to_euler('XYZ').x for b in closed] for n in refs}
        means={n:sum(x[:-1])/(COUNT-1) for n,x in deltas.items()}
        for j,basis in enumerate(closed):
            for n in list(sen.digits)+['clavicle_l','clavicle_r','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r']:
                basis[n]=base[n].copy()
            for n in refs:
                loc,q,scale=basis[n].decompose();swing=(deltas[n][j]-means[n])*(.30 if kind=='walk' else .35)
                basis[n]=Matrix.LocRotScale(loc,q@Quaternion(Vector((1,0,0)),swing),scale)
            p=c.br.Pose(rig).fk(basis)
            if kind=='run':
                for side,extra in [('l',30),('r',25)]:p.rotate('lowerarm_'+side,Quaternion(p.axis('upperarm_'+side,0),math.radians(extra)))
            f=frame(sen,p,kind,j);sen.tt.rotation_euler.z=0;m.old.show(sen,f)
            rows.append(p.basis());record.append({'phase':j/(COUNT-1),'sole':sole(sen,selected),'pelvis':list(p.head('pelvis')),'foot':{s:list(p.head('foot_'+s)) for s in 'lr'},'left_wrist':c.br.wrist_bend(p,'l',sen.grip['l']['straight'])})
        result[kind]=rows;metrics[kind]=record
        print('## RAW',kind,lo,hi,'solemin',min(x for r in record for x in r['sole'].values()),'pelvisZ',min(r['pelvis'][2] for r in record),max(r['pelvis'][2] for r in record),flush=True)
    write('transfer.json',{'source':str(DONOR),'sha256':c.shot.sha(DONOR),'creator':'Quaternius','license':'CC0-1.0','original_modes':original_modes,'clips':CLIPS,'raw_adapted_basis':result});write('raw_metrics.json',metrics)
def load_rows(sen,kind):
    data=json.loads((HERE/'transfer.json').read_text())['raw_adapted_basis'][kind]
    return [c.br.Pose(sen.rig).fk({n:Matrix(x) for n,x in b.items()}) for b in data]
def proof():
    sen=setup();root=m.prior.prior.source;root.OUT=OUT
    for kind in CLIPS:
        for j,p in enumerate(load_rows(sen,kind)):
            if j%8:continue
            f=frame(sen,p,kind,j)
            for label,angle in [('front',0),('side',90),('quarter',45)]:root.render(sen,f,'raw_'+kind+'_'+label,angle)
def smooth(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def fit():
    sen=setup();selected=boots(sen);sel=v.c.regions(sen);allowed=v.seam_permissions(sen);fitted={};records={};raw=json.loads((HERE/'raw_metrics.json').read_text())
    for kind in CLIPS:
        poses=load_rows(sen,kind);rows=[];report=[];stride=1.296 if kind=='walk' else 2.592
        ranges={'l':(0,28),'r':(32,60)} if kind=='walk' else {'l':(1,14),'r':(33,46)}
        for j,source in enumerate(poses):
            if '--probe' in sys.argv and j not in (0,8,24,40,56):continue
            p=source.clone();u=j/64
            # Local upper-arm X is the calibrated elbow plane, not the
            # character's lateral shoulder-swing axis. Reapply the measured
            # original donor excursion about chest-right, in the gait plane.
            b=p.basis();swings={}
            for side in 'lr':
                n='upperarm_'+side;base=Matrix(MOUNT['basis'][n]);delta=base.to_quaternion().inverted()@b[n].to_quaternion()
                swings[side]=delta.to_euler('XYZ').x;b[n]=base
            p=c.br.Pose(sen.rig).fk(b)
            for side in 'lr':p.rotate('upperarm_'+side,Quaternion(sen.chest_rot(p)@Vector((1,0,0)),-swings[side]))
            if kind=='run':
                # Keep original coordinated hips/spine/legs; moderate the
                # sprint's forward inclination and vertical pelvis excursion.
                basis=p.basis()
                loc,q,scale=basis['pelvis'].decompose();mean=sum(r['pelvis'][2] for r in raw[kind][:-1])/64
                loc.z-=.30*(p.head('pelvis').z-mean)
                basis['pelvis']=Matrix.LocRotScale(loc,Quaternion().slerp(q,.70),scale)
                for n in ['spine_01','spine_02','spine_03','neck_01','Head']:
                    loc,q,scale=basis[n].decompose();basis[n]=Matrix.LocRotScale(loc,Quaternion().slerp(q,.70),scale)
                p=c.br.Pose(sen.rig).fk(basis)
            targets={};feet={s:source.m['foot_'+s].copy() for s in 'lr'}
            for side in 'lr':
                target=feet[side].translation.copy();start,end=ranges[side];k=j
                if j==64 and side=='l':k=0
                weight=smooth((k-start+3)/3)*smooth((end+3-k)/3)
                if kind=='run':target.y*=.52;target.z=.085+(target.z-.085)*.75
                # A planted ankle follows the ground; heel/toe roll is retained
                # and the actual boot bottom is fitted below, not a guessed ankle.
                pin_y=(-.220 if kind=='walk' else -.270*.52)+stride*(k-start)/64
                target.y=target.y*(1-weight)+pin_y*weight
                target.x=target.x*(1-weight)+( .093 if side=='l' else -.093)*weight
                targets[side]=(target,weight)
            # A small reference-floor lift gives the limb solver room while
            # keeping the donor's hip movement. No limb lengths/scales change.
            p.apply('pelvis',Matrix.Translation((0,0,.025)))
            reach=[]
            for iteration in range(3):
                sen.tt.rotation_euler.z=0;m.old.show(sen,frame(sen,p,kind,j));bottom=sole(sen,selected)
                for side in 'lr':
                    target,weight=targets[side]
                    if iteration==0:
                        dz=(.0008-bottom[side])*weight
                        target.z=p.head('foot_'+side).z+dz
                    else:target.z+=max(0,.0008-bottom[side])
                    # Outside a stance window retain intended flight, lifting
                    # only an actual penetrated sole.
                    target.z+=max(0,.0008-(bottom[side]+target.z-p.head('foot_'+side).z))
                    distance=(target-p.head('thigh_'+side)).length;maximum=p.length['thigh_'+side]+p.length['calf_'+side]-.004
                    if distance>maximum:
                        vertical=max(.5,abs((target-p.head('thigh_'+side)).normalized().z))
                        p.apply('pelvis',Matrix.Translation((0,0,-(distance-maximum)/vertical-.002)))
                    pole=(source.head('calf_'+side)-(source.head('thigh_'+side)+source.head('foot_'+side))/2).normalized()
                    short,knee=c.br.hinge_limb(p,'thigh_'+side,'calf_'+side,target,pole,sen.signs['thigh_'+side])
                    p.set('foot_'+side,Matrix.Translation(p.head('foot_'+side))@feet[side].to_3x3().to_4x4())
                    reach.append(short)
            # Keep the accepted hinge/wrist/fingers, move shoulders outward
            # and carry the free forearm slightly forward of the quiver.
            p.rotate('upperarm_l',Quaternion(sen.chest_front(p),math.radians(4 if kind=='walk' else 7)))
            p.rotate('upperarm_r',Quaternion(sen.chest_rot(p)@Vector((1,0,0)),math.radians(-20 if kind=='walk' else -50)))
            p.rotate('lowerarm_r',Quaternion(p.axis('upperarm_r',0),math.radians(10)))
            sen.tt.rotation_euler.z=0;m.old.show(sen,frame(sen,p,kind,j));bottom=sole(sen,selected)
            hits,contacts=a.totals(sen,sel,allowed);quiver={s:a.quiver_contacts(sen,sel,s) for s in 'lr'};grip=sen.H@(p.m['hand_l']@Matrix(MOUNT['bow_mount'])).translation
            props={n:sum(c.bs.crossings_away(o,[b],[grip],.12) for b in sen.body+sen.review_shield+[sen.quiver]) for n,o in [('bow',sen.bow),('string',sen.string)]}
            r={'phase':u,'sole':bottom,'foot':{s:list(p.head('foot_'+s)) for s in 'lr'},'body_hits':hits,'contact_regions':contacts,'quiver':quiver,'props':props,'reach_short_m':max(reach),'knee':{s:a.knee(p,s) for s in 'lr'},'left_elbow':a.left_signed(p),'right_elbow':a.signed_bend(p),'left_wrist':c.br.wrist_bend(p,'l',sen.grip['l']['straight'])};report.append(r);rows.append(p.basis())
            write('fit_progress.json',{'kind':kind,'rows':report})
            if j%8==0 or hits or sum(props.values()) or sum(quiver.values()):print('## FIT',kind,j,'sole',bottom,'hits',hits,props,quiver,'reach',max(reach),flush=True)
        if '--probe' not in sys.argv:rows[-1]=rows[0]
        fitted[kind]=rows;records[kind]={'stride_m':stride,'plants':ranges,'rows':report}
    suffix='_probe' if '--probe' in sys.argv else ''
    write('fitted'+suffix+'.json',{'basis':fitted,'mount':MOUNT['bow_mount'],'rest_nock':MOUNT['rest_nock'],'source_sha256':c.shot.sha(SOURCE)});write('fit_metrics'+suffix+'.json',records)
def fit_proof():
    sen=setup();root=m.prior.prior.source;root.OUT=OUT;data=json.loads((HERE/'fitted.json').read_text())['basis']
    for kind in CLIPS:
        for j,b in enumerate(data[kind]):
            if j%8:continue
            f=frame(sen,c.br.Pose(sen.rig).fk({n:Matrix(x) for n,x in b.items()}),kind,j)
            for label,angle in [('front',0),('side',90),('quarter',45)]:root.render(sen,f,'fit_'+kind+'_'+label,angle)
def polish():
    sen=setup();data=json.loads((HERE/'fitted.json').read_text());selected=boots(sen);records={};protected_digits=set()
    model=c.br.Pose(sen.rig)
    for side in 'lr':protected_digits.update(set(model.subtree('hand_'+side))-{'hand_'+side})
    for kind,rows in data['basis'].items():
        out=[];report=[]
        for j,b in enumerate(rows):
            basis={n:Matrix(mat) for n,mat in b.items()}
            # The transferred nondeforming fingertip leaves counter-rotated
            # after their parent fingers were restored. Keep all original
            # hand descendants, including end markers, not just weighted digits.
            for name in protected_digits:basis[name]=Matrix(MOUNT['basis'][name])
            p=c.br.Pose(sen.rig).fk(basis);reach=[]
            if kind=='run':
                feet={s:p.m['foot_'+s].copy() for s in 'lr'};targets={s:feet[s].translation.copy() for s in 'lr'}
                for iteration in range(3):
                    for side in 'lr':
                        # A stable anterior patella direction avoids the raw
                        # donor's almost-collinear knee-plane reversal at keys1/58.
                        pole=Vector((.08 if side=='l' else -.08,-1,0))
                        short,knee=c.br.hinge_limb(p,'thigh_'+side,'calf_'+side,targets[side],pole,sen.signs['thigh_'+side]);reach.append(short)
                        p.set('foot_'+side,Matrix.Translation(p.head('foot_'+side))@feet[side].to_3x3().to_4x4())
                    sen.tt.rotation_euler.z=0;m.old.show(sen,frame(sen,p,kind,j));bottom=sole(sen,selected)
                    for side in 'lr':targets[side].z+=max(0,.0015-bottom[side])
            if kind=='run':p.apply('pelvis',Matrix.Translation((0,0,.0015)))
            clean={}
            for name,mat in p.basis().items():
                loc,q,scale=mat.decompose();clean[name]=Matrix.LocRotScale(loc,q.normalized(),Vector((1,1,1)))
            p=c.br.Pose(sen.rig).fk(clean);sen.tt.rotation_euler.z=0;m.old.show(sen,frame(sen,p,kind,j))
            report.append({'phase':j/64,'sole':sole(sen,selected),'reach_short_m':max(reach,default=0),'knees':{s:a.knee(p,s) for s in 'lr'}});out.append(clean)
            if j%16==0:print('## polish',kind,j,report[-1],flush=True)
        out[-1]=out[0];data['basis'][kind]=out;records[kind]=report
    data['extra_run_floor_margin_m']=.0015
    write('fitted.json',data);write('polish.json',{'protected_hand_descendants':sorted(protected_digits),'records':records,'source_sha256':c.shot.sha(SOURCE),'scope':'Restore all original local hand descendant controls including nondeforming leaves; stable anterior knee pole on run only, with unchanged native lengths and ankle travel. Extra1.5mm whole-run floor margin for interpolated boot bottoms.'})
if __name__=='__main__':{'extract':extract,'proof':proof,'fit':fit,'fit_proof':fit_proof,'polish':polish}[sys.argv[sys.argv.index('--')+1]]()
