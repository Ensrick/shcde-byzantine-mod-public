"""Native whole-cycle directional review. No mesh-layer rotation or install."""
import sys,json,shutil
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_directions_r68 as edit
c=edit.c;base=edit.base;OUT=edit.OUT

def main():
    s=edit.source.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text())
    paths=[Path(__file__),Path(edit.__file__),Path(edit.source.__file__),Path(edit.source.old.__file__),c.OUT/'fit_probe.json',c.old.SHIELD_SCENE,c.old.prior.source.REFERENCE,base.warrior.rb.MODEL_BLEND]
    frozen={str(p):base.sha(p) for p in paths}
    protected=[base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],s['stage'].sc.horse_mesh,*s['shieldparts']]
    guards={o.name:c.old.prior.cloth.geometry_digest(o) for o in protected}
    mats={m.name:c.old.prior.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R68_Connected_Stationary_Shooting')
    base.hc.gk.aim_camera(cam,Vector((0,-.05,1.40)),Vector((-1,1,-.18)),3.45)
    images={};checks=[];previous={};endpoints={}
    for i in range(32):
        f,_=edit.source.apply(s,i,rows)
        zero=None
        for name,degrees in edit.AIMS:
            if zero is not None and edit.weight(i+1)==0:
                new,original_r,first_path=zero;r={**original_r,'aim_degrees':degrees,'identical_zero_turn_reuse':True}
            else:
                new,r=edit.apply(s,f,degrees)
            p=new['pose'];r={**r,'phase':i+1,'aim':name}
            r['failures']=[]
            if max(r['arm_target_error_m'].values())>=.001:r['failures'].append('reach')
            if max(r['shield_contacts'].values()):r['failures'].append('shield')
            if any(r['elbow_contacts'][side]['elbow_torso_pairs'] or r['elbow_contacts'][side]['elbow_capsule_clearance_m']<0 for side in 'lr'):r['failures'].append('elbow')
            if max(r['wrist_bend_deg'].values())>35:r['failures'].append('wrist')
            r['step_deg']={n:c.short_delta(p.m[n].to_quaternion(),previous[name].m[n].to_quaternion()) for n in ('spine_01','spine_02','spine_03','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')} if name in previous else {}
            previous[name]=p
            if i==0:endpoints[name]=p
            if i==31:r['loop_pose_error']=max(float(np.abs(np.array(p.m[n])-np.array(endpoints[name].m[n])).max()) for n in p.order)
            path=OUT/'_frames'/name/f'{i+1:02d}.png';path.parent.mkdir(parents=True,exist_ok=True)
            if r.get('identical_zero_turn_reuse'):shutil.copyfile(first_path,path)
            else:base.hc.gk.render_png(cam,path,(512,512))
            images[str(path.relative_to(OUT))]=base.sha(path)
            if name=='forward' and edit.weight(i+1)==0:zero=(new,r,path)
            checks.append(r)
            if r['failures']:print('## R68 FAILED',i+1,name,r['failures'],flush=True)
        print('## R68 native phase complete',i+1,flush=True)
    assert all(c.old.prior.cloth.geometry_digest(bpy.data.objects[n])==h for n,h in guards.items())
    assert all(c.old.prior.r14.r6.material_signature(bpy.data.materials[n])==h for n,h in mats.items())
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    result=dict(source_hashes=frozen,protected_geometry=guards,checks=checks,frames=images,aims=edit.AIMS,
        shot_table=c.old.prior.shot.ba.SHOT_TABLE,shot_entry_ms=50,author_review='pending',installed=False,checks_pass=not any(r['failures'] for r in checks),
        scope='Eight relative aim directions with horse facing fixed; connected spine and complete arms over approved R67. Full native cycles including recovery.',
        limitations=['Finite sampled contacts and local wrist controls, not continuous full-body collision or clinical anatomy certification.','No mantle or moving shooting in this preview.','One horse facing; does not yet certify the 8-by-8 sprite bank.','No game installation or export.'])
    (OUT/'review_receipt.json').write_text(json.dumps(result,indent=2))
    assert result['checks_pass'],'Directional candidate has failed phases; inspect receipt before showing a finished preview'
if __name__=='__main__':main()
