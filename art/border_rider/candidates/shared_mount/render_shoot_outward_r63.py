"""Native full-cycle R63 review and actual arm/surface checks."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Quaternion,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_outward_r63 as correction
r62=correction.r62;fit=correction.fit;old=correction.old;base=correction.base;OUT=correction.OUT
VIEWS=r62.VIEWS

def main():
    rows=json.loads((OUT/'fit_probe.json').read_text());assert len(rows)==32
    final='--final' in sys.argv
    fitting=OUT/('shield_fit_final.json' if final else 'shield_fit.json')
    trials=OUT/('shield_fit_final_trials.json' if final else 'shield_fit_trials.json')
    frozen={str(p):base.sha(p) for p in (Path(__file__),Path(correction.__file__),Path(r62.__file__),Path(fit.__file__),Path(old.__file__),
        old.prior.source.REFERENCE,old.SHIELD_SCENE,base.br.DATA/'actions.json',OUT/'fit_probe.json',fit.OUT/'fit_probe.json',
        fitting,trials,HERE/'fit_shield_outward_r63.py')}
    shield_fit=json.loads(fitting.read_text())
    assert base.sha(old.OUT/'mount.json')==shield_fit['source_mount_sha256']
    assert base.sha(trials)==shield_fit['trial_receipt_sha256']
    s=old.setup();baseline_mount=s['mount'].copy()
    s['mount']=Matrix.Translation((0,-shield_fit['proximal_shift_m'],0))@s['mount']
    stage=s['stage'];p0=base.br.Pose(stage.sc.rig).fk({});cal=fit.audit.calibration(p0,'l')
    cal['radial_lower']=p0.m['lowerarm_l'].to_3x3().inverted()@fit.physical_hand(p0).col[0]
    guards={o.name:old.prior.cloth.geometry_digest(o) for o in (base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],stage.sc.horse_mesh,stage.kit['bow'],*s['shieldparts'])}
    mats={m.name:old.prior.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    source_rows=json.loads((fit.OUT/'fit_probe.json').read_text())
    probes='--probe' in sys.argv
    indices=(0,8,11,20,23,27,31) if probes else range(32)
    frames=[];original=[];checks=[];images={};previous=None;first=None
    for i,row in enumerate(rows):
        source=old.apply(s,i);f=r62.restore(s,source,row);frames.append(f);original.append(source)
        fit.apply_frame(s,f);p=f['pose'];measured=correction.measure(s,p,cal)
        assert measured['elbow_hinge_error_deg']<.06
        assert measured['forearm_off_axis_swing_deg']<.06
        assert abs(measured['forearm_axial_roll_deg'])<85.1
        assert measured['shield_outward_error_deg']<.2,(i,measured)
        assert measured['physical_wrist']['bend_deg']<30.02 and abs(measured['physical_wrist']['twist_deg'])<70.02
        gaps=max((p.head(lo)-p.tail(up)).length for up,lo in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l')]);assert gaps<3e-6
        ids,pts=old.prior.source.source_hand_local(stage)
        error=float(np.abs(pts-np.array(s['reference']['hand_local_coordinates'])).max());assert ids==s['reference']['ids'] and error<3e-6
        nonarm=max(float(np.abs(np.array(p.m[n])-np.array(source['pose'].m[n])).max()) for n in p.order if n not in p.subtree('upperarm_l'));assert nonarm<4e-6
        quats={n:p.m[n].to_quaternion() for n in ('upperarm_l','lowerarm_l','hand_l')}
        steps={n:correction.short_delta(q,previous[n]) for n,q in quats.items()} if previous else {}
        if first is None:first=quats
        previous=quats
        checks.append(dict(phase=i+1,**measured,original_fist_error_m=error,connection_gap_m=gaps,non_arm_matrix_error=nonarm,
            step_deg=steps,shield_contacts=old.contacts(s)))
    closure={n:correction.short_delta(q,previous[n]) for n,q in first.items()};assert max(closure.values())<.1
    # Independently replay half phases through actual connected FK.
    sweep=[]
    for i in range(31):
        basis=old.prior.r28.r26.rigid_blend_basis(frames[i]['pose'].basis(),frames[i+1]['pose'].basis(),.5)
        p=base.br.Pose(stage.sc.rig).fk(basis);m=correction.measure(s,p,cal)
        sweep.append(dict(phase=i+1.5,**m))
        assert m['elbow_hinge_error_deg']<.15 and m['forearm_off_axis_swing_deg']<.15
        assert m['shield_outward_error_deg']<8,(i,m)
        assert m['physical_wrist']['bend_deg']<31 and abs(m['physical_wrist']['twist_deg'])<71
    bad=r62.restore(s,original[20],source_rows[20]);negative=correction.measure(s,bad['pose'],cal)
    assert negative['shield_outward_error_deg']>60
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    backend='CPU';prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX';prefs.get_devices()
        if any(d.type=='OPTIX' for d in prefs.devices):
            for d in prefs.devices:d.use=d.type=='OPTIX'
            bpy.context.scene.cycles.device='GPU';backend='OPTIX'
    except (TypeError,RuntimeError):pass
    cam=base.hc.gk.ensure_camera('R63_Outward_Arm_Review')
    folder='_probe' if probes else ('_frames_final' if final else '_frames')
    for i in indices:
        fit.apply_frame(s,frames[i])
        for view,d in VIEWS.items():
            base.hc.gk.aim_camera(cam,Vector((0,-.25,1.90)),Vector(d),1.85)
            dest=OUT/folder/view/f'{i+1:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(512,512));images[str(dest.relative_to(OUT))]=base.sha(dest)
        if not probes and i in (8,20,27):
            candidate_mount=s['mount'].copy();s['mount']=baseline_mount
            before=r62.restore(s,original[i],source_rows[i]);fit.apply_frame(s,before)
            base.hc.gk.aim_camera(cam,Vector((0,-.25,1.90)),Vector(VIEWS['quarter']),1.85)
            dest=OUT/folder/'before_quarter'/f'{i+1:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(512,512));images[str(dest.relative_to(OUT))]=base.sha(dest)
            s['mount']=candidate_mount
            fit.apply_frame(s,frames[i])
        if i==20:
            for o in s['shieldparts']:o.hide_render=True
            for view,d in VIEWS.items():
                if view=='game':continue
                base.hc.gk.aim_camera(cam,Vector((0,-.25,1.90)),Vector(d),1.85)
                dest=OUT/folder/('unobstructed_'+view)/'21.png';dest.parent.mkdir(parents=True,exist_ok=True)
                base.hc.gk.render_png(cam,dest,(512,512));images[str(dest.relative_to(OUT))]=base.sha(dest)
            for o in s['shieldparts']:o.hide_render=False
        print('## R63 rendered',i+1,'outward',round(checks[i]['shield_outward_error_deg'],3),'contacts',checks[i]['shield_contacts'],flush=True)
    assert all(old.prior.cloth.geometry_digest(bpy.data.objects[n])==h for n,h in guards.items())
    assert all(old.prior.r14.r6.material_signature(bpy.data.materials[n])==h for n,h in mats.items())
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    receipt=dict(source_hashes=frozen,source_meshes=guards,protected_materials=len(mats),checks=checks,half_phase_sweep=sweep,
        shield_fitting=shield_fit,
        loop_closure_deg=closure,rejected_R62_direction_fixture=negative,frames=images,cycles_backend=backend,
        shot_table=old.prior.shot.ba.SHOT_TABLE,shot_entry_ms=50,author_review='pending',installed=False,
        scope='Single stationary horse/aim action. Original geometry, fingers, non-left-arm motion and timing preserved. Outward forearm plus supported native shield; calibrated flexion and axial roll measured separately.',
        limitations=['No clinical anatomical envelope certification.','No moving gait or eight independent aim headings.','Shield surface pairs remain raw diagnostics; clearance is not assumed.','No cloth mantle integration or sprite deployment.'])
    name='probe_receipt.json' if probes else ('final_review_receipt.json' if final else 'full_review_receipt.json')
    (OUT/name).write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R63 complete',name,len(images),'native images',flush=True)

if __name__=='__main__':main()
