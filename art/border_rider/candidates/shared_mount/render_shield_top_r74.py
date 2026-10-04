"""A bounded rigid fitting, preserving every R68 pose and weapon relationship."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shield_top_r74 as edit
source=edit.source;c=edit.c;base=edit.base;OUT=edit.OUT
VIEWS={'front_left':(-1,1,-.18),'front':(0,1,-.12),'rear_left':(-1,-1,-.15),'shield_side':None}

def main():
    OUT.mkdir(parents=True,exist_ok=True);s=source.source.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text())
    paths=[Path(__file__),Path(edit.__file__),Path(edit.prior.__file__),Path(source.__file__),Path(source.source.__file__),c.OUT/'fit_probe.json',c.old.SHIELD_SCENE,c.old.prior.source.REFERENCE,base.warrior.rb.MODEL_BLEND]
    frozen={str(p):base.sha(p) for p in paths}
    protected=[base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],s['stage'].sc.horse_mesh,*s['shieldparts']]
    guards={o.name:c.old.prior.cloth.geometry_digest(o) for o in protected}
    mats={m.name:c.old.prior.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    choices=[(13,mm/1000,yaw,offset/1000,up/1000) for yaw in (-4,-3,-2,-5) for up in (2,4,6,8,10,12) for offset in (14,16,18) for mm in range(12,23,2)]
    choices.sort(key=lambda q:(abs(q[2]+4), (q[1]-.010)**2+(q[3]-.004)**2+(q[4]-.002)**2))
    preflight=[]
    # Prune known tight poses before repeating the expensive complete body bank.
    for phase,aim in ((1,0),(19,0),(20,-180),(22,-180),(20,0)):
        f,_=source.source.apply(s,phase-1,rows);f,_=source.apply(s,f,aim)
        targets=edit.prior.target_trees(s);accepted=[]
        for recipe in choices:
            result=edit.apply(s,f,*recipe,targets=targets)
            preflight.append(dict(phase=phase,aim_degrees=aim,recipe=recipe,**result))
            if not any(result['contacts'].values()):accepted.append(recipe)
        choices=accepted
        print('## R74 targeted clearance',phase,aim,'remaining',choices,flush=True)
    (OUT/'preflight.json').write_text(json.dumps(preflight,indent=2))
    assert choices,'No preflight fitting survives; preserve prior preview'
    choices=choices[:8]
    checks=[];frames={};display=base.warrior._STATE['display']
    for i in range(32):
        original,_=source.source.apply(s,i,rows)
        zero=None
        for name,degrees in source.AIMS:
            if zero is not None and source.weight(i+1)==0:
                f,first=zero
                record={**first,'aim':name,'aim_degrees':degrees,'identical_zero_turn_reuse':True}
                frames[(name,i+1)]=f;checks.append(record);continue
            f,r=source.apply(s,original,degrees)
            targets=edit.prior.target_trees(s)
            before=c.old.prior.cloth.geometry_digest(display)
            baseline=[p.matrix_basis.copy() for p in s['stage'].sc.rig.pose.bones]
            record=dict(phase=i+1,aim=name,aim_degrees=degrees,candidates={},r68_fist_error_m=r['original_fist_error_m'])
            for tilt in choices:
                t=edit.apply(s,f,*tilt,targets=targets);record['candidates'][str(tilt)]=t
                assert max(float(np.abs(np.array(p.matrix_basis)-np.array(m)).max()) for p,m in zip(s['stage'].sc.rig.pose.bones,baseline))==0,'Shield fitting changed the rig'
            assert c.old.prior.cloth.geometry_digest(display)==before,'Shield fitting changed body geometry'
            frames[(name,i+1)]=f;checks.append(record)
            if name=='forward' and source.weight(i+1)==0:zero=(f,record)
        print('## R74 shield sweep phase',i+1,flush=True)
    valid=[d for d in choices if all(max(r['candidates'][str(d)]['contacts'].values())==0 for r in checks)]
    chosen=valid[0] if valid else None
    (OUT/'contact_sweep.json').write_text(json.dumps(dict(checks=checks,selected_tilt_deg=chosen),indent=2))
    assert chosen is not None,'Every tested inward shield fitting has contacts; preserve baseline'
    print('## R74 selected fixed mount tilt',chosen,'degrees; complete aim/phase sweep passed',flush=True)
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R74_Shield_Tilt_Review');images={};active={}
    def apply_frame(f,tilt):
        active['frame']=f
        c.fit.apply_frame(s,f);s['flex'].apply(f);return edit.apply(s,f,*tilt)
    def render(key,view):
        if view=='shield_side':
            f=active['frame']
            original=s['stage'].sc.rig.matrix_world@f['pose'].m['lowerarm_l']@edit.mount(s,8,.010,-4,.004,.002)
            base.hc.gk.aim_camera(cam,original@edit.prior.PIVOT,original.to_3x3().col[0].normalized(),.68)
        else:
            base.hc.gk.aim_camera(cam,Vector((0,-.40,1.90)),Vector(VIEWS[view]),1.65)
        path=OUT/'_frames'/key;path.parent.mkdir(parents=True,exist_ok=True)
        base.hc.gk.render_png(cam,path,(640,640));images[str(path.relative_to(OUT))]=base.sha(path)
    for phase in range(1,33):
        f=frames[('forward',phase)]
        apply_frame(f,chosen)
        for view in ('front_left','rear_left'):render(f'after/{view}/{phase:02d}.png',view)
        if phase==20:
            for view in VIEWS:render(f'after/{view}/{phase:02d}.png',view)
            apply_frame(f,(8,.010,-4,.004,.002))
            for view in VIEWS:render(f'before/{view}/{phase:02d}.png',view)
        print('## R74 full native review',phase,flush=True)
    for name,degrees in source.AIMS:
        f=frames[(name,20)];apply_frame(f,chosen);render(f'aims/{name}.png','rear_left')
    assert all(c.old.prior.cloth.geometry_digest(bpy.data.objects[n])==h for n,h in guards.items())
    assert all(c.old.prior.r14.r6.material_signature(bpy.data.materials[n])==h for n,h in mats.items())
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    result=dict(source_hashes=frozen,protected_geometry=guards,frames=images,chosen_tilt_deg=chosen,aims=source.AIMS,
        checks=checks,shot_table=c.old.prior.shot.ba.SHOT_TABLE,shot_entry_ms=50,checks_pass=True,author_review='pending',installed=False,
        scope='Only increased upper-edge shield pitch, unchanged R72 face yaw, bounded outward/upper/longitudinal rigid forearm fitting; exact unchanged R68 anatomy, palms, bow, arrow, source meshes, materials, horse and timing. 256 aim/phase contact samples per angle; full forward cycle rendered from two close cameras plus static aim/side comparisons.',
        limitations=['Sampled shield crossings, not continuous full-body contact certification.','Directional timing remains the separate R68 draft.','No moving shots, mantle integration, sprite export or installation.'])
    (OUT/'review_receipt.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
