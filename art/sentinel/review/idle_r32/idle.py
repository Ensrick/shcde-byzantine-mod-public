"""Current equipped ready idle, adapted from original CC0 Idle_Loop.

Original cyclic upper-body movement is recentered on the accepted shot-ready
endpoint. Supported pelvis/legs and original fingers stay unchanged; no new
breathing sine wave, stance distortion, equipment resizing or shared edits.
"""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;OUT=HERE/'out';OUT.mkdir(exist_ok=True)
ROOT=HERE.parents[3];FPS=60;DURATION=2.5;ACTION='Sentinel_Ready_Idle_R32'
SOURCE=HERE.parent/'direct_up_r31/Sentinel_Direct_Up_Bow_R31.blend'
CANDIDATE=HERE/(ACTION+'.blend')
DONOR=ROOT/'art/shared_humanoid/assets/UAL1_Standard.glb'
def module(name,path):
    sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
pk=module('r32_frozen',HERE.parent/'direct_up_r31/package.py');m=pk.m;c=m.c
CHANGED=['spine_01','spine_02','spine_03','neck_01','Head']
def write(name,data):(HERE/name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
def extract():
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=FPS
    bpy.ops.import_scene.gltf(filepath=str(DONOR));rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
    rig.animation_data_create();ac=bpy.data.actions['Idle_Loop'];rig.animation_data.action=ac
    if ac.slots:rig.animation_data.action_slot=ac.slots[0]
    rows=[]
    for j in range(151):
        bpy.context.scene.frame_set(j);bpy.context.view_layer.update()
        rows.append({n:list(rig.pose.bones[n].matrix_basis.to_quaternion()) for n in CHANGED})
    write('donor.json',{'source_sha256':c.shot.sha(DONOR),'creator':'Quaternius','license':'CC0-1.0','action':'Idle_Loop','fps':FPS,'duration_s':DURATION,'rotations':rows})
def setup(candidate=False):
    c.SOURCE=CANDIDATE if candidate else SOURCE;c.a.r18.CANDIDATE=c.SOURCE
    c.a.HERE=HERE;c.a.OUT=OUT;c.a.r18.r17.HERE=HERE
    sen=m.setup();return sen
def start(sen):
    sen.rig.animation_data.action=bpy.data.actions[m.ACTION]
    f=pk.native(sen,0);sen.rig.animation_data.action=None
    return f
def fit_rows(sen):
    f=start(sen);base=f['pose'].basis();mount=f['pose'].m['hand_l'].inverted()@f['bow']
    rest=f['bow'].inverted()@f['nock'];donor=json.loads((HERE/'donor.json').read_text())['rotations'];rows=[]
    for j,row in enumerate(donor):
        basis={n:mat.copy() for n,mat in base.items()}
        for n in CHANGED:
            loc,q,scale=base[n].decompose()
            delta=Quaternion(donor[0][n]).inverted()@Quaternion(row[n])
            # Preserve the source's actual cyclic rotation amplitude and timing.
            basis[n]=Matrix.LocRotScale(loc,q@delta,scale)
        # Original donor endpoints differ slightly. Distribute their measured
        # quaternion residual through the cycle with zero-slope endpoint weight.
        u=j/(len(donor)-1);closing=u*u*u*(u*(u*6-15)+10)
        for n in CHANGED:
            loc,q,scale=basis[n].decompose()
            residual=Quaternion(donor[0][n]).inverted()@Quaternion(donor[-1][n])
            q=q@Quaternion((1,0,0,0)).slerp(residual.inverted(),closing)
            basis[n]=Matrix.LocRotScale(loc,q,scale)
        p=c.br.Pose(sen.rig).fk(basis);bow=p.m['hand_l']@mount
        rows.append({'pose':p,'bow':bow,'nock':bow@rest,'arrow':None,'source_phase':1,'time_s':j/FPS,'phase':j+1})
    write('mount.json',{'bow_mount':c.shot.plain(mount),'rest_nock':list(rest)})
    return rows
def build():
    sen=setup();rows=fit_rows(sen)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));baseline=pk.protected_snapshot();materials=pk.p.materials();mounts=pk.old.mounts()
    actions={a.name:pk.old.action_hash(a) for a in bpy.data.actions}
    rig=bpy.data.objects[c.br.RIG];original=rig.animation_data.action;frame=bpy.context.scene.frame_current
    poses={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    action=bpy.data.actions.new(ACTION);action.use_fake_user=True;rig.animation_data.action=action
    times=np.arange(len(rows),dtype=float)+1;bases=[f['pose'].basis() for f in rows]
    for n in rows[0]['pose'].m:
        trs=[b[n].decompose() for b in bases];qs=[x[1].copy() for x in trs]
        for j in range(1,len(qs)):
            if qs[j-1].dot(qs[j])<0:qs[j].negate()
        for prop,values in [('location',[x[0] for x in trs]),('scale',[x[2] for x in trs]),('rotation_quaternion',qs)]:
            if prop=='rotation_quaternion' and rig.pose.bones[n].rotation_mode!='QUATERNION':
                prop='rotation_euler';values=[q.to_euler(rig.pose.bones[n].rotation_mode) for q in qs]
            for i in range(len(values[0])):
                fc=action.fcurves.new(f'pose.bones["{n}"].{prop}',index=i,action_group=n);fc.keyframe_points.add(len(rows))
                fc.keyframe_points.foreach_set('co',np.column_stack([times,[v[i] for v in values]]).ravel())
                for k in fc.keyframe_points:k.interpolation='LINEAR'
                fc.update()
    action['source_sha256']=c.shot.sha(SOURCE);action['reference_sha256']=c.shot.sha(DONOR)
    action['equipment_adapter']='review/idle_r32/idle.py: braced constant hand-local bow, R29 deformation in RAM'
    rig.animation_data.action=original;bpy.context.scene.frame_set(frame)
    for n,mat in poses.items():rig.pose.bones[n].matrix_basis=mat
    bpy.context.view_layer.update();bpy.context.scene.render.fps=FPS;bpy.context.scene.frame_end=len(rows)
    assert pk.protected_snapshot()==baseline and pk.p.materials()==materials and pk.old.mounts()==mounts
    assert {a.name:pk.old.action_hash(a) for a in bpy.data.actions if a.name!=ACTION}==actions
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE),check_existing=False)
    write('preservation.json',{'source_sha256':c.shot.sha(SOURCE),'candidate_sha256':c.shot.sha(CANDIDATE),'baseline':baseline,'materials':materials,'mounts':mounts,'original_actions':actions,'new_action':ACTION,'fps':FPS,'duration_s':DURATION,'frame_count':151,'vendor_meshes_saved':False})
    write('intended.json',{'basis':[{n:c.shot.plain(mat) for n,mat in r['pose'].basis().items()} for r in rows]})
    print('## R32 saved 151 frames preserving',len(actions),'actions',flush=True)
def native(sen,t):
    frame=1+t*FPS;bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame));bpy.context.view_layer.update()
    p=c.br.Pose(sen.rig).fk({b.name:b.matrix_basis.copy() for b in sen.rig.pose.bones})
    data=json.loads((HERE/'mount.json').read_text());bow=p.m['hand_l']@Matrix(data['bow_mount'])
    return {'pose':p,'bow':bow,'nock':bow@Vector(data['rest_nock']),'arrow':None,'source_phase':1,'phase':round(t*FPS)+1,'time_s':t}
def audit(quick=False):
    sen=setup(True);sen.rig.animation_data.action=bpy.data.actions[ACTION]
    v=m.old.geom.v;selected=v.c.regions(sen);allowed=v.seam_permissions(sen);soles={};records=[]
    first=native(sen,0);first_basis=first['pose'].basis();sen.apply(first['pose'])
    for obj in sen.body:
        if obj.type!='MESH' or not obj.vertex_groups:continue
        co,_,weights=m.old.fit.c.evaluated(sen,obj.name)
        for side in 'lr':
            ids=[i for i,w in enumerate(weights) if sum(q for n,q in w.items() if n in ('foot_'+side,'ball_'+side))>.85]
            if ids:soles[(obj.name,side)]=[i for i in ids if co[i].z<min(co[j].z for j in ids)+.012]
    assert all(sum(len(ids) for (_,s),ids in soles.items() if s==side)>10 for side in 'lr')
    times=[j/12 for j in range(31)] if quick else [j/120 for j in range(301)]
    for t in times:
        f=native(sen,t);sen.tt.rotation_euler.z=0;mechanical=m.old.show(sen,f)
        contacts,_=v.check(sen,selected,allowed)
        pairs=sum(sum(x['surface_pairs'].values()) for x in contacts.values());inside=sum(sum(x['contained_points'].values()) for x in contacts.values())
        grip=sen.H@f['bow'].translation
        props={name:sum(c.bs.crossings_away(obj,[o],[grip],.12) for o in sen.body+sen.review_shield+[sen.quiver]) for name,obj in [('bow',sen.bow),('string',sen.string)]}
        solemin={s:1. for s in 'lr'}
        for (name,s),ids in soles.items():
            co,_,_=m.old.fit.c.evaluated(sen,name);solemin[s]=min(solemin[s],min((sen.H@co[i]).z for i in ids))
        basis=f['pose'].basis()
        fingers=max(max(abs(basis[n][i][k]-first_basis[n][i][k]) for i in range(4) for k in range(4)) for n in sen.digits)
        records.append({'time_s':t,'arm_pairs':pairs,'contained':inside,'contact_regions':contacts,'prop_pairs':props,'sole_min_m':solemin,'finger_local_error':fingers,'bow_mechanics':mechanical})
        if pairs or inside or sum(props.values()):print('## R32 CONTACT',t,pairs,inside,props,flush=True)
        elif len(records)%20==0:print('## R32 check',len(records),'/',len(times),flush=True)
    last=native(sen,DURATION)
    loop=max(abs(first['pose'].m[n][i][k]-last['pose'].m[n][i][k]) for n in first['pose'].m for i in range(4) for k in range(4))
    report={'candidate_sha256':c.shot.sha(CANDIDATE),'samples':len(records),'records':records,'loop_matrix_error':loop,'contacts_pass':all(r['arm_pairs']==0 and r['contained']==0 and sum(r['prop_pairs'].values())==0 for r in records),'sole_vertices':{str(k):len(v) for k,v in soles.items()},'limitations':'Sampled equipped arm/body surface and containment checks, bow/string contacts excluding 12cm grip region, original fingers and selected soles. No continuous collision, clinical anatomy, balance, all strap contacts, sprite/carrier timing or game test.'}
    write('quick_audit.json' if quick else 'audit.json',report)
    print('## R32 summary',report['contacts_pass'],loop,flush=True)
def fresh():
    receipt=json.loads((HERE/'preservation.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    source_rig=bpy.data.objects[c.br.RIG];source_rig.animation_data.action=bpy.data.actions[m.ACTION]
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    source_basis={b.name:b.matrix_basis.copy() for b in source_rig.pose.bones}
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
    assert pk.protected_snapshot()==receipt['baseline'] and pk.p.materials()==receipt['materials'] and pk.old.mounts()==receipt['mounts']
    assert {a.name:pk.old.action_hash(a) for a in bpy.data.actions if a.name!=ACTION}==receipt['original_actions']
    rig=bpy.data.objects[c.br.RIG];rig.animation_data.action=bpy.data.actions[ACTION];maximum=0.;steps=[];first=None;previous=None;last=None;fixed_error=0.;entry_error=0.
    for j,basis in enumerate(json.loads((HERE/'intended.json').read_text())['basis']):
        bpy.context.scene.frame_set(j+1);bpy.context.view_layer.update();wanted=c.br.Pose(rig).fk({n:Matrix(mat) for n,mat in basis.items()})
        maximum=max(maximum,max(abs(rig.pose.bones[n].matrix[i][k]-mat[i][k]) for n,mat in wanted.m.items() for i in range(4) for k in range(4)))
        current={n:rig.pose.bones[n].matrix.copy() for n in wanted.m}
        if first is None:first=current
        if previous is not None:
            steps.append(max(math.degrees(previous[n].to_quaternion().rotation_difference(mat.to_quaternion()).angle) for n,mat in current.items()))
        previous=current;last=current
        fixed_error=max(fixed_error,max(abs(rig.pose.bones[n].matrix_basis[i][k]-mat[i][k]) for n,mat in source_basis.items() if n not in CHANGED for i in range(4) for k in range(4)))
        if j==0:entry_error=max(abs(rig.pose.bones[n].matrix_basis[i][k]-mat[i][k]) for n,mat in source_basis.items() for i in range(4) for k in range(4))
    assert maximum<2e-5
    assert fixed_error<2e-5 and entry_error<2e-5
    write('saved_scene_audit.json',{'candidate_sha256':c.shot.sha(CANDIDATE),'fresh_reopen':True,'protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved':True,'source_action_count':len(receipt['original_actions']),'native_matrix_max_error':maximum,'samples':151})
    write('continuity.json',{'candidate_sha256':c.shot.sha(CANDIDATE),'samples':151,'fps':FPS,'largest_native_step_deg':max(steps),'loop_endpoint_matrix_error':max(abs(first[n][i][k]-last[n][i][k]) for n in first for i in range(4) for k in range(4)),'protected_local_channels_error':fixed_error,'accepted_shot_entry_local_error':entry_error,'limitations':'Every saved native frame; local linear quaternion-component interpolation, not physical inertia or clinical ROM. Equipped contact checks are separate.'})
def render(proof=False):
    sen=setup(True);sen.rig.animation_data.action=bpy.data.actions[ACTION]
    first=native(sen,0);front=sen.H.to_3x3()@sen.chest_front(first['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    indices=[0,30,60,90,120,150] if proof else list(range(0,151,2))
    root=m.prior.prior.source;root.OUT=OUT
    for j in indices:
        f=native(sen,j/FPS)
        for label,angle in [('front',zero),('left',zero+90),('right',zero-90),('rear',zero+180),('close',45)]:root.render(sen,f,label,angle)
        root.render(sen,f,'game',45,True)
        if j%20==0:print('## R32 rendered',j,flush=True)
    inputs=c.shot.inputs()
    for p in [SOURCE,CANDIDATE,DONOR,HERE/'idle.py',HERE/'donor.json',HERE/'mount.json',HERE.parent/'recurve_unwind_r29/bow.py']:
        inputs[p.relative_to(ROOT).as_posix()]=c.shot.sha(p)
    write('review_inputs.json',{'candidate_sha256':c.shot.sha(CANDIDATE),'source_inputs':inputs,'fps':30,'duration_s':DURATION,'views':['front','left','right','rear','quarter','game'],'author_review':'pending','installed':False})
if __name__=='__main__':{'extract':extract,'build':build,'fresh':fresh,'quick':lambda:audit(True),'full':audit,'proof':lambda:render(True),'clips':render}[sys.argv[sys.argv.index('--')+1]]()
