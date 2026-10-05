"""Complete straight-rear riding-shot probe/render; no exports or installation."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import riding_rear_r84 as edit
base=edit.base;c=edit.c;OUT=edit.OUT

def main():
    OUT.mkdir(parents=True,exist_ok=True);s=edit.setup();probe='--probe' in sys.argv
    frozen={str(Path(m.__file__)):base.sha(Path(m.__file__)) for m in list(sys.modules.values()) if getattr(m,'__file__',None) and Path(m.__file__).parent==HERE}
    for p in (Path(__file__),base.warrior.rb.MODEL_BLEND,c.old.SHIELD_SCENE,c.old.prior.source.REFERENCE,c.OUT/'fit_probe.json',edit.source.OUT/'review_receipt.json',OUT.parent/'shoot_forearm_r79/review_receipt.json',OUT.parent/'shoot_forearm_r79/pose_probe.json'):
        frozen[str(p)]=base.sha(p)
    guards={o.name:c.old.prior.cloth.geometry_digest(o) for o in (base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],s['stage'].sc.horse_mesh,*s['shieldparts'])}
    mats={m.name:c.old.prior.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    checks=[];frames=[];previous=None
    offsets=(0,.2,.4,.6)
    for offset in offsets:
        previous=None
        for i in (range(edit.COUNT) if offset==0 else range(0,edit.COUNT,8)):
            up=edit.upper(s,i/edit.FPS);low=edit.lower(s,i/edit.FPS,offset);f,carry=edit.combine(s,up,low)
            try:bow,fit=edit.apply(s,f);r=edit.check(s,up,low,f,carry,bow,fit)
            except Exception as err:
                (OUT/'failed_evaluation.json').write_text(json.dumps(dict(index=i+1,horse_offset_s=offset,time_s=i/edit.FPS,error=repr(err),completed_checks=checks),indent=2));raise
            r.update(index=i+1,horse_offset_s=offset)
            r['step_deg']={n:c.short_delta(f['pose'].m[n].to_quaternion(),previous.m[n].to_quaternion()) for n in ('pelvis','spine_03','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')} if previous else {}
            if offset==0 and max(r['step_deg'].values(),default=0)>22:r['failures'].append('continuity')
            previous=f['pose'];checks.append(r)
            if offset==0:frames.append(f)
            if r['failures']:print('## R84 FAILED',offset,i+1,r['failures'],flush=True)
            if i%12==0:print('## R84 sampled',offset,i+1,flush=True)
        print('## R84 offset checked',offset,flush=True)
    (OUT/'pose_probe.json').write_text(json.dumps(checks,indent=2))
    if probe:return
    assert not any(r['failures'] for r in checks),'Riding-shot checks failed; inspect probe before rendering'
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R84_Rear_Riding_Shooting');images={}
    views={'side':(-1,0,-.12),'game':(0,.866,-.5)}
    for i,f in enumerate(frames):
        edit.apply(s,f)
        for view,direction in views.items():
            path=OUT/'_frames'/view/f'{i+1:03d}.png';path.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.aim_camera(cam,Vector((0,0,1.55)),Vector(direction),4.25)
            base.hc.gk.render_png(cam,path,(672,672));images[str(path.relative_to(OUT))]=base.sha(path)
        print('## R84 rendered',i+1,flush=True)
    assert all(c.old.prior.cloth.geometry_digest(bpy.data.objects[n])==h for n,h in guards.items())
    assert all(c.old.prior.r14.r6.material_signature(bpy.data.materials[n])==h for n,h in mats.items())
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    receipt=dict(source_hashes=frozen,protected_geometry=guards,checks=checks,frames=images,native_fps=edit.FPS,native_output_count=edit.COUNT,
        shot_seconds=edit.SHOT_SECONDS,horse_cycle_seconds=edit.HORSE_SECONDS,duration_seconds=edit.COUNT/edit.FPS,
        shot_table=s['shot_table'],author_review='pending',installed=False,checks_pass=True,
        scope='One straight-rear relative firing direction and one galloping horse facing. Exact accepted R79 stationary leftward rear action carried onto R80 connected gallop,3.6s action plus.4s settled recovery; five.8s source horse cycles.120 complete primary samples and15 sampled phases at each of three additional gait-start offsets.',
        limitations=['Finite sample checks, not full continuous collision or clinical anatomy certification.','Back-spear fitting retained including author-accepted R79 overlap; no full spear contact sweep.','Mantle not integrated.','Other firing directions, horse facings and native layer seam/export remain pending.'])
    (OUT/'review_receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
