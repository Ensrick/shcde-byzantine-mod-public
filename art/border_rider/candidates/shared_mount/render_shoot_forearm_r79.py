"""Native whole-cycle directional review. No mesh-layer rotation or install."""
import sys,json,shutil
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_forearm_r79 as edit
import shield_top_r74 as shield
c=edit.c;base=edit.base;OUT=HERE.parents[1]/'review/shoot_forearm_r79'

def main():
    s=edit.source.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text())
    paths=[Path(__file__),Path(edit.__file__),Path(edit.prior.__file__),Path(edit.prior.prior.__file__),Path(edit.prior.prior.prior.__file__),Path(edit.source.__file__),Path(edit.source.old.__file__),Path(shield.__file__),Path(shield.prior.__file__),c.OUT/'fit_probe.json',c.old.SHIELD_SCENE,c.old.prior.source.REFERENCE,base.warrior.rb.MODEL_BLEND]
    frozen={str(p):base.sha(p) for p in paths}
    protected=[base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],s['stage'].sc.horse_mesh,*s['shieldparts']]
    guards={o.name:c.old.prior.cloth.geometry_digest(o) for o in protected}
    mats={m.name:c.old.prior.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R79_Connected_Stationary_Shooting')
    views={'front_left':(-1,1,-.18),'rear_left':(-1,-1,-.15)}
    images={};checks=[];previous={};endpoints={}
    source_frames=[]
    for j in range(32):
        f,_=edit.source.old.apply(s,j,rows)
        source_frames.append(edit.cache_source(s,edit.source.correct(s,f)))
    curve=edit.PoseCurve(source_frames)
    native_frames=[]
    for i in range(edit.FRAME_COUNT):
        t=i/edit.FPS
        f=curve.frame(s,t)
        zero=None
        for name,degrees in [('rear',180)]:
            if zero is not None and f['cached_torso_deg']==0:
                new,original_r,first_path=zero;r={**original_r,'aim_degrees':degrees,'identical_zero_turn_reuse':True}
            else:
                new,r=edit.apply(s,f,degrees)
                r['source_shield_contacts']=r['shield_contacts']
                r['shield_fit']=shield.apply(s,new,13,.010,-4,.004,.002)
                r['shield_contacts']=r['shield_fit']['contacts']
            p=new['pose'];r={**r,'phase':i+1,'time_s':t,'source_phase':f['p'],'aim':name}
            r['failures']=[]
            if max(r['arm_target_error_m'].values())>=.001:r['failures'].append('reach')
            # The author accepted the visible R74 fitting. Retain its sampled
            # contact observations separately without calling them zero/passed.
            if any(r['elbow_contacts'][side]['elbow_torso_pairs'] or r['elbow_contacts'][side]['elbow_capsule_clearance_m']<0 for side in 'lr'):r['failures'].append('elbow')
            if max(r['wrist_bend_deg'].values())>35:r['failures'].append('wrist')
            if abs(r['forearm_review']['after']['forearm_axial_roll_deg'])>85:r['failures'].append('forearm_roll')
            if abs(r['forearm_review']['after']['physical_wrist']['twist_deg'])>70:r['failures'].append('wrist_twist')
            if r['shield_contacts']['bow'] or r['shield_contacts']['string']:r['failures'].append('shield_bow_string')
            if .82<=t<=3.0 and r['shield_contacts']['torso']:r['failures'].append('turn_shield_torso')
            r['step_deg']={n:c.short_delta(p.m[n].to_quaternion(),previous[name].m[n].to_quaternion()) for n in ('spine_01','spine_02','spine_03','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')} if name in previous else {}
            if r['step_deg'] and max(r['step_deg'].values())>18:r['failures'].append('continuity')
            previous[name]=p
            if i==0:endpoints[name]=p
            if i==edit.FRAME_COUNT-1:r['loop_pose_error']=max(float(np.abs(np.array(p.m[n])-np.array(endpoints[name].m[n])).max()) for n in p.order)
            native_frames.append(new)
            assert r['aim_degrees']==180 and r['torso_turn_deg']>=0
            checks.append(r)
            if r['failures']:print('## R79 FAILED',i+1,name,r['failures'],flush=True)
        print('## R79 native phase complete',i+1,flush=True)
    (OUT/'pose_probe.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    assert not any(r['failures'] for r in checks),'Full action pose probe failed; no final native render emitted'
    for i,new in enumerate(native_frames):
        c.fit.apply_frame(s,new);s['flex'].apply(new);shield.apply(s,new,13,.010,-4,.004,.002)
        for view,direction in views.items():
            path=OUT/'_frames'/view/'rear'/f'{i+1:03d}.png';path.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.aim_camera(cam,Vector((0,-.35,1.80)),Vector(direction),1.95)
            base.hc.gk.render_png(cam,path,(512,512));images[str(path.relative_to(OUT))]=base.sha(path)
        print('## R79 rendered phase',i+1,flush=True)
    assert all(c.old.prior.cloth.geometry_digest(bpy.data.objects[n])==h for n,h in guards.items())
    assert all(c.old.prior.r14.r6.material_signature(bpy.data.materials[n])==h for n,h in mats.items())
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    result=dict(source_hashes=frozen,protected_geometry=guards,checks=checks,frames=images,aims=edit.AIMS,
        shot_table=list(range(1,edit.FRAME_COUNT+1)),duration_ms=3600,unchanged_aims=[a for a in edit.AIMS if a[0]!='rear'],native_fps=edit.FPS,gif_durations_ms=[round((i+1)*1000/edit.FPS/10)*10-round(i*1000/edit.FPS/10)*10 for i in range(edit.FRAME_COUNT)],author_review='pending',installed=False,checks_pass=not any(r['failures'] for r in checks),
        shield_clearance_author_review='Accepted shown R74 fitting, 2026-10-04; numeric contacts retained separately',motion_changed=True,
        scope='Complete R67 source action fitted with continuous whole-rig rotation curves to 108 continuous native poses, slower decelerating leftward rear turn and thoracic-weighted spine twist, R74 author-approved shield angle/visible fitting. Straight rear relative aim with horse facing fixed; connected spine and complete arms over approved R67. Full native cycles including recovery, rendered from two fixed close cameras.',
        limitations=['Finite sampled contacts and local wrist controls, not continuous full-body collision or clinical anatomy certification.','R74 fitting retained; new rear bow/shield contacts remain pending and are not covered by the earlier fitting approval.','Rear turn/recovery timing changed; seven other directions remain unchanged.','No mantle or moving shooting in this preview.','One horse facing; does not yet certify the 8-by-8 sprite bank.','No game installation or export.'])
    (OUT/'review_receipt.json').write_text(json.dumps(result,indent=2))
    assert result['checks_pass'],'Directional candidate has failed phases; inspect receipt before showing a finished preview'
if __name__=='__main__':main()
