"""Current Sentinel shield on the existing R38 shot; isolated native review."""
import sys,json,math
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_anchor_r38 as prior
import sentinel_shields_r51 as shields
base=prior.base
OUT=base.ART/'border_rider/review/shoot_shield_r57'
SHIELD_SCENE=base.ART/'border_rider/review/sentinel_shields_r51/_work/Border_Rider_Sentinel_Shield_chi_rho_R51.blend'

def mount():
    OUT.mkdir(parents=True,exist_ok=True)
    receipt=json.loads((shields.OUT/'receipt.json').read_text())
    row=next(r for r in receipt['patterns'] if r['key']=='chi_rho')
    assert base.sha(Path(bpy.data.filepath))==row['candidate_sha256']
    bpy.context.scene.frame_set(1)
    root=bpy.data.objects['BR_Sentinel_Shield_chi_rho'];rig=root.parent
    bone=rig.matrix_world@rig.pose.bones[root.parent_bone].matrix
    local=bone.inverted()@root.matrix_world
    data=dict(source=str(SHIELD_SCENE),source_sha256=base.sha(SHIELD_SCENE),bone=root.parent_bone,local_mount=list(map(list,local)),
              geometry={o.name:prior.cloth.geometry_digest(o) for o in root.children if o.type=='MESH'})
    (OUT/'mount.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print('## R57 current shield mount measured',root.parent_bone,flush=True)

def setup():
    mount=json.loads((OUT/'mount.json').read_text());assert base.sha(SHIELD_SCENE)==mount['source_sha256']
    reference=prior.source.reference_snapshot()
    stage,originals,frozen=prior.r14.prepare();prior.source.validate_reference(stage,reference)
    native_horse_pose=stage.horse_pose
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    idle,_,_=prior.r28.build(stage,originals,socket,.50)
    idle=[prior.r28.gesture(stage,prior.r28.synchronize_seat(stage,f)) for f in idle]
    prior.r28.r26.install_horse_samples(stage,idle);rest=idle[0];prior.r23.apply(stage,rest,True)
    dye=prior.cloth.install(stage,base);prior.cloth.tint(dye,base,base.cs.RED)
    stage.sc.horse_rest();bpy.context.view_layer.update()
    gear=prior.reins.rear.build(stage,base);prior.reins.rear.r30.tint(gear,base,base.cs.RED)
    prior.r23.apply(stage,rest,True)
    actor,upper=prior.shot.build(stage,rest)
    stage.horse_pose=native_horse_pose
    moving=prior.movement.build(stage,rest)
    prior.r28.r26.install_horse_samples(stage,idle);prior.r23.apply(stage,rest,True)
    parts={key:obj for key,(obj,index) in base.warrior._STATE.get('parts',{}).items()}
    if not parts:parts=base.warrior.build_parts()
    row=next(r for r in json.loads(shields.REGISTRY.read_text())['patterns'] if r['key']=='chi_rho')
    root,shieldparts,fit,donor=shields.append_pattern(row)
    root.parent=stage.sc.tt;root.parent_type='OBJECT';root.matrix_parent_inverse=Matrix.Identity(4)
    root['attachment_bone']='lowerarm_l';root['measured_mount_source']=str(SHIELD_SCENE)
    arrow=base.br.build_arrow();arrow.name='BR_R57_Shooting_Arrow';arrow.parent=stage.sc.tt
    string=base.br.mesh_object('BR_R57_Drawn_String',bmesh.new(),base.br.material('br_string','string'),parent=stage.sc.tt)
    return dict(stage=stage,reference=reference,rest=rest,idle=idle,moving=moving,upper=upper,gear=gear,parts=parts,
                shield=root,shieldparts=shieldparts,mount=Matrix(mount['local_mount']),donor=donor,arrow=arrow,string=string,frozen=frozen)

def apply(s,upper=0,lower=0,moving=False):
    stage=s['stage'];low=(s['moving'] if moving else s['idle'])[lower];up=s['upper'][upper]
    prior.r28.r26.install_horse_samples(stage,s['moving'] if moving else s['idle'])
    # Connected pose: carry the original shot's upper-body local rotations on
    # the current gait pelvis, preserving the independent source clocks.
    basis=low['pose'].basis();upperbasis=up['pose'].basis()
    for n in up['pose'].subtree('spine_01'):basis[n]=upperbasis[n].copy()
    p=base.br.Pose(stage.sc.rig).fk(basis)
    carry=p.m['spine_03']@up['pose'].m['spine_03'].inverted()
    f={**low,'pose':p,'bow_m':carry@up['bow_m'],'spear':carry@up['spear'],'reins':[]}
    f['strap']=base.br.strap_path(p,stage.kit['anchors'],f['spear'])
    prior.r23.apply(stage,f,True);prior.reins.apply(s['gear'],stage,base,{**f,'pose':s['rest']['pose']})
    stage.kit['bow_string'].hide_render=True
    s['shield'].matrix_basis=stage.sc.rig.matrix_world@p.m['lowerarm_l']@s['mount']
    nock=carry@up['nock'];base.br.replace_mesh(s['string'],base.warrior.string_path_mesh(f['bow_m'],nock))
    s['arrow'].hide_render=up.get('arrow') is None
    if up.get('arrow') is not None:s['arrow'].matrix_basis=carry@up['arrow']
    for name in ('BR_Chi_Rho_Shield_Arm','BR_Chi_Rho_Shield_Saddle'):
        if name in bpy.data.objects:bpy.data.objects[name].hide_render=True
    bpy.context.view_layer.update()
    return f

def contacts(s):
    stage=s['stage'];sp=s['shieldparts'];parts=s['parts']
    targets={'bow':[stage.kit['bow']],'string':[s['string']],'arrow':[] if s['arrow'].hide_render else [s['arrow']],
             'torso':[parts['upper']],'horse':[stage.sc.horse_mesh]}
    return {name:base.bm.crossings(sp,base.bm.tree_of(obs)) if obs else 0 for name,obs in targets.items()}

def probe():
    OUT.mkdir(parents=True,exist_ok=True);s=setup()
    base.rs.setup_render(base.CFG,16);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('BR_R57_Shield_Shooting')
    rows=[]
    for phase in range(32):
        apply(s,phase);ids,pts=prior.source.source_hand_local(s['stage'])
        assert ids==s['reference']['ids']
        error=float(np.max(np.abs(pts-np.array(s['reference']['hand_local_coordinates']))));assert error<3e-6
        rows.append(dict(phase=phase+1,shield_contacts=contacts(s),source_fist_error_m=error))
        if phase in (0,8,20,24,31):
            for view,d in {'game':base.hc.GAME_DIR,'front_left':(-1,1,-.20),'back_left':(-1,-1,-.20)}.items():
                base.hc.gk.aim_camera(cam,Vector((0,-.25,1.70)),Vector(d),2.25)
                dest=OUT/'proof'/f'{view}_{phase+1:02d}.png';dest.parent.mkdir(exist_ok=True)
                base.hc.gk.render_png(cam,dest,(560,560))
        print('## R57 shot phase',phase+1,rows[-1]['shield_contacts'],flush=True)
    for n,h in s['donor'].items():assert prior.cloth.geometry_digest(bpy.data.objects[n])==h,n
    (OUT/'probe.json').write_text(json.dumps(dict(checks=rows,author_review='pending',installed=False,
        scope='Current Sentinel shield, unchanged R38 shot arm/fist poses; connected upper body on current pelvis. No melee changes.'),indent=2),encoding='utf-8')
    print('## R57 shield shooting proof complete',flush=True)

if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'probe'
    {'mount':mount,'probe':probe}[mode]()
