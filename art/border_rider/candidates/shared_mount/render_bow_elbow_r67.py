"""Complete native elbow correction replay and negative regression samples."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_elbow_r67 as edit
c=edit.c;base=edit.base;OUT=edit.OUT
VIEWS={'front':(0,1,-.12),'left':(-1,0,-.12),'left_rear':(-1,-1,-.16),'right':(1,0,-.12),'game':(0,.866,-.5)}
def main():
    OUT.mkdir(parents=True,exist_ok=True);s=edit.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text())
    paths=[Path(__file__),Path(edit.__file__),Path(edit.old.__file__),edit.old.OUT/'diagnosis.json',c.OUT/'fit_probe.json',Path(edit.old.old.__file__),c.old.SHIELD_SCENE,c.old.prior.source.REFERENCE,base.warrior.rb.MODEL_BLEND]
    frozen={str(p):base.sha(p) for p in paths}
    guards={o.name:c.old.prior.cloth.geometry_digest(o) for o in (base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],s['stage'].sc.horse_mesh,*s['shieldparts'])}
    mats={m.name:c.old.prior.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R67_Elbows');images={};checks=[];baseline=[];last=None
    def render(key,d):
        base.hc.gk.aim_camera(cam,Vector((0,-.50,1.90)),Vector(d),1.85)
        path=OUT/'_frames'/key;path.parent.mkdir(parents=True,exist_ok=True)
        base.hc.gk.render_png(cam,path,(512,512));images[str(path.relative_to(OUT))]=base.sha(path)
    for i in range(32):
        before_contact=None
        if i in (3,7):
            before,br=edit.old.apply(s,i,rows);before_contact=edit.contacts(s,before['pose']);baseline.append(dict(phase=i+1,arms=before_contact))
            for v in ('front','left','right'):render(f'before/{v}/{i+1:02d}.png',VIEWS[v])
        f,r=edit.apply(s,i,rows);p=f['pose'];r['before_elbow_contacts']=before_contact
        r['step_deg']={n:c.short_delta(p.m[n].to_quaternion(),last.m[n].to_quaternion()) for n in ('upperarm_l','lowerarm_l','upperarm_r','lowerarm_r','hand_r')} if last else {}
        ids,pts=c.old.prior.source.source_hand_local(s['stage']);r['original_fist_error_m']=float(np.abs(pts-np.array(s['reference']['hand_local_coordinates'])).max())
        assert ids==s['reference']['ids'] and r['original_fist_error_m']<3e-6
        r['arm_basis']={n:list(map(list,p.basis([n])[n])) for n in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')}
        # Collect every phase even if a candidate fails; expose the failing
        # neighborhoods together rather than accept an isolated still.
        for v,d in VIEWS.items():render(f'{v}/{i+1:02d}.png',d)
        checks.append(r);last=p
        print('## R67 full',i+1,'elbows',{side:r['elbow_contacts'][side]['elbow_torso_pairs'] for side in 'lr'},'wrist',r['physical_wrist_bend_deg'],'shield',r['shield_contacts'],flush=True)
    assert all(c.old.prior.cloth.geometry_digest(bpy.data.objects[n])==h for n,h in guards.items())
    assert all(c.old.prior.r14.r6.material_signature(bpy.data.materials[n])==h for n,h in mats.items())
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    passing=all(all(x['elbow_contacts'][side]['elbow_torso_pairs']==0 and x['elbow_contacts'][side]['elbow_capsule_clearance_m']>=0 for side in 'lr') and max(x['shield_contacts'].values())==0 for x in checks)
    result=dict(source_hashes=frozen,protected_geometry=guards,checks=checks,baseline=baseline,frames=images,shot_table=c.old.prior.shot.ba.SHOT_TABLE,shot_entry_ms=50,author_review='pending',installed=False,checks_pass=passing,
        scope='Early elbow paths and matching recovery over R66, palm targets/nock/bow fixed; right fist rotates rigidly to relax wrist bend; original fists and source geometry/materials unchanged; one stationary aim.',
        limitations=['Actual elbow-region vs padded torso surface crossings plus a conservative closed convex torso envelope with 50mm elbow-center margin; sampled, not full-body continuous collision certification.','No moving-shot or independent aim headings.','No sprite export or installation.'])
    (OUT/'review_receipt.json').write_text(json.dumps(result,indent=2))
    assert any(x['arms']['r']['elbow_torso_pairs']>0 for x in baseline),'Negative regression did not find the rejected clip'
    assert passing,'Native elbow/torso or shield contact checks failed; inspect all failing phases'
if __name__=='__main__':main()
