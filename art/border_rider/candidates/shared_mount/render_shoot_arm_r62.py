"""Fresh replay and complete equipped action review, with source protection."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Quaternion,Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_arm_r62 as fit
old=fit.old;base=fit.base;OUT=fit.OUT
VIEWS={'front':(0,1,-.12),'side':(-1,0,-.12),'quarter':(-1,1,-.16),'game':base.hc.GAME_DIR}

def restore(s,f,row):
    basis=f['pose'].basis()
    for bone,key in [('upperarm_l','upper_basis_wxyz'),('lowerarm_l','lower_basis_wxyz'),('hand_l','hand_basis_wxyz')]:
        basis[bone]=Quaternion(row[key]).to_matrix().to_4x4()
    p=base.br.Pose(s['stage'].sc.rig).fk(basis)
    up=s['upper'][row['phase']-1];carry=f['pose'].m['spine_03']@up['pose'].m['spine_03'].inverted()
    return {**f,'p':row['phase'],'pose':p,'bow_m':Matrix(row['bow_matrix']),'nock':carry@up['nock'],'arrow':Matrix(row['arrow_matrix']) if row['arrow_matrix'] is not None else None}

def main():
    report=OUT/'fit_probe.json';rows=json.loads(report.read_text());assert len(rows)==32
    frozen={str(p):base.sha(p) for p in (Path(__file__),Path(fit.__file__),Path(old.__file__),Path(old.prior.shot.__file__),old.prior.source.REFERENCE,old.SHIELD_SCENE,base.br.DATA/'actions.json',report)}
    s=old.setup();stage=s['stage'];cal=fit.audit.calibration(base.br.Pose(stage.sc.rig).fk({}),'l')
    source_meshes={o.name:old.prior.cloth.geometry_digest(o) for o in (base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],stage.sc.horse_mesh,stage.kit['bow'],*s['shieldparts'])}
    mats={m.name:old.prior.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    backend='CPU'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX';prefs.get_devices()
        available=[d for d in prefs.devices if d.type=='OPTIX']
        if available:
            for d in prefs.devices:d.use=d.type=='OPTIX'
            bpy.context.scene.cycles.device='GPU';backend='OPTIX'
    except (TypeError,RuntimeError):pass
    print('## R62 native Cycles backend',backend,flush=True)
    cam=base.hc.gk.ensure_camera('R62_Full_Equipped_Review');checks=[];images={};previous=None;first=None
    for i,row in enumerate(rows):
        original=old.apply(s,i);f=restore(s,original,row);p=f['pose'];fit.apply_frame(s,f)
        measured=fit.audit.measure(p,cal,'l')
        assert measured['hinge_plane_error_deg']<.06
        assert measured['lower_off_hinge_swing_deg']<.06
        fore=(p.head('hand_l')-p.head('lowerarm_l')).normalized();bend=math.degrees(fit.physical_hand(p).col[1].angle(fore))
        assert bend<=30.02,(i,bend)
        gaps=max((p.head(lo)-p.tail(up)).length for up,lo in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l')]);assert gaps<3e-6
        ids,pts=old.prior.source.source_hand_local(stage);error=float(np.abs(pts-np.array(s['reference']['hand_local_coordinates'])).max());assert ids==s['reference']['ids'] and error<3e-6
        nonarm=max(float(np.abs(np.array(p.m[n])-np.array(original['pose'].m[n])).max()) for n in p.order if n not in p.subtree('upperarm_l'));assert nonarm<4e-6
        quats={n:p.m[n].to_quaternion() for n in ('upperarm_l','lowerarm_l','hand_l')}
        step={n:math.degrees(q.rotation_difference(previous[n]).angle) for n,q in quats.items()} if previous else {}
        if first is None:first=quats
        previous=quats
        checks.append(dict(phase=i+1,physical_wrist_bend_deg=bend,physical_wrist_twist_deg=row['physical_wrist_twist_deg'],
            original_fist_error_m=error,non_arm_matrix_error=nonarm,connection_gap_m=gaps,
            anatomy=measured,step_deg=step,shield_contacts=old.contacts(s)))
        for view,d in VIEWS.items():
            base.hc.gk.aim_camera(cam,Vector((0,-.25,1.90)),Vector(d),1.85)
            dest=OUT/'_frames'/view/f'{i+1:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(512,512));images[str(dest.relative_to(OUT))]=base.sha(dest)
        if i in (8,20,27):
            for view,d in VIEWS.items():
                if view=='game':continue
                base.hc.gk.aim_camera(cam,Vector((0,-.25,1.90)),Vector(d),1.85)
                # Original source at exactly the same phase, camera and lights.
                old.apply(s,i);dest=OUT/'_frames'/('before_'+view)/f'{i+1:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                base.hc.gk.render_png(cam,dest,(512,512));images[str(dest.relative_to(OUT))]=base.sha(dest)
                fit.apply_frame(s,f)
            if i==20:
                for o in s['shieldparts']:o.hide_render=True
                for view,d in VIEWS.items():
                    if view=='game':continue
                    base.hc.gk.aim_camera(cam,Vector((0,-.25,1.90)),Vector(d),1.85)
                    dest=OUT/'_frames'/('unobstructed_'+view)/'21.png';dest.parent.mkdir(parents=True,exist_ok=True)
                    base.hc.gk.render_png(cam,dest,(512,512));images[str(dest.relative_to(OUT))]=base.sha(dest)
                for o in s['shieldparts']:o.hide_render=False
        print('## R62 full action',i+1,'/32',round(bend,2),flush=True)
    assert all(old.prior.cloth.geometry_digest(bpy.data.objects[n])==h for n,h in source_meshes.items())
    assert all(old.prior.r14.r6.material_signature(bpy.data.materials[n])==h for n,h in mats.items())
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    closure={n:math.degrees(q.rotation_difference(previous[n]).angle) for n,q in first.items()};assert max(closure.values())<.1
    (OUT/'full_review_receipt.json').write_text(json.dumps(dict(source_hashes=frozen,source_meshes=source_meshes,material_count=len(mats),checks=checks,
        loop_closure_deg=closure,frames=images,shot_table=old.prior.shot.ba.SHOT_TABLE,shot_entry_ms=50,cycles_backend=backend,
        scope='Fresh FK replay of complete 32-phase left bow-arm correction. Native source body, fists, geometry and materials protected. Horse held still; other upper/body motion unchanged.',
        limitations=['Single fixed horse heading. Moving gait/asynchronous clock combinations not tested.','Shield contacts are raw surface-pair diagnostics, not a clearance certificate.','New mantle not integrated; anatomical/visual acceptance pending.'],author_review='pending',installed=False),indent=2),encoding='utf-8')
    print('## R62 complete full equipped review',len(images),'frames',flush=True)
if __name__=='__main__':main()
