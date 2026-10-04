"""Full native shooting-cycle inspection including the previously jittery recovery."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import draw_arm_r66 as edit
c=edit.c;base=edit.base;OUT=edit.OUT
VIEWS={'front':(0,1,-.12),'right':(1,0,-.12),'rear':(1,-1,-.16),'game':(0,.866,-.5)}
def main():
    probe='--probe' in sys.argv;OUT.mkdir(parents=True,exist_ok=True)
    paths=[Path(__file__),Path(edit.__file__),Path(edit.old.__file__),Path(edit.old.previous.__file__),Path(c.old.__file__),Path(c.fit.__file__),Path(c.r62.__file__),Path(c.old.prior.shot.__file__),Path(c.old.prior.shot.ba.__file__),OUT/'diagnosis.json',c.OUT/'fit_probe.json',c.old.SHIELD_SCENE,base.warrior.rb.MODEL_BLEND,base.warrior.rb.MODEL_DATA,c.old.prior.source.REFERENCE]
    frozen={str(p):base.sha(p) for p in paths}
    s=edit.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text())
    guards={o.name:c.old.prior.cloth.geometry_digest(o) for o in (base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],s['stage'].sc.horse_mesh,*s['shieldparts'])}
    mats={m.name:c.old.prior.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R66_Draw_Arm');images={};checks=[];last=None
    folder='_probe' if probe else '_frames'
    for i in ([0,3,5,8,15,20,21,23,27,31] if probe else range(32)):
        f,r=edit.apply(s,i,rows);p=f['pose']
        r['shield_contacts']=c.old.contacts(s)
        r['step_deg']={n:c.short_delta(p.m[n].to_quaternion(),last.m[n].to_quaternion()) for n in edit.NAMES} if last and not probe else {}
        ids,pts=c.old.prior.source.source_hand_local(s['stage']);r['original_fist_error_m']=float(np.abs(pts-np.array(s['reference']['hand_local_coordinates'])).max())
        assert ids==s['reference']['ids'] and r['original_fist_error_m']<3e-6
        assert r['bone_length_error_m']<2e-6 and abs(r['string_error_m'])<2e-6
        assert r['hinge_plane_error_deg']<.05
        r['right_basis']={n:list(map(list,p.basis([n])[n])) for n in edit.NAMES}
        for view,d in VIEWS.items():
            base.hc.gk.aim_camera(cam,Vector((0,-.50,1.9)),Vector(d),1.85)
            path=OUT/folder/view/f'{i+1:02d}.png';path.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,path,(512,512));images[str(path.relative_to(OUT))]=base.sha(path)
        checks.append(r);last=p
        print('## R66 rendered',i+1,'wrist',round(r['physical_wrist_bend_deg'],1),'step', {k:round(v,1) for k,v in r['step_deg'].items()},'contacts',r['shield_contacts'],flush=True)
    assert all(c.old.prior.cloth.geometry_digest(bpy.data.objects[n])==h for n,h in guards.items())
    assert all(c.old.prior.r14.r6.material_signature(bpy.data.materials[n])==h for n,h in mats.items())
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    receipt=dict(source_hashes=frozen,protected_geometry=guards,checks=checks,frames=images,shot_table=c.old.prior.shot.ba.SHOT_TABLE,shot_entry_ms=50,author_review='pending',installed=False,
      scope='Connected right-arm smoothing with source-calibrated elbow; fixed original fists, exact accepted left arm/shield and R65 bow recipe; dependent nock and held arrow follow the real palm.',
      limitations=['One stationary relative-aim cycle; other aim directions and moving shooting not covered.','No suitable human-authored bow donor was found in the installed library.','Sampled shield contacts are not full-body continuous collision certification.','No sprite export or installation.'])
    (OUT/('probe_receipt.json' if probe else 'review_receipt.json')).write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
