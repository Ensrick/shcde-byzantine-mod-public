"""Native equipment complaint views, then complete approved-pose replay."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_unroll_r65 as edit
c=edit.c;base=edit.base;OUT=edit.OUT

def main():
    probe='--probe' in sys.argv
    OUT.mkdir(parents=True,exist_ok=True)
    paths=[Path(__file__),Path(edit.__file__),Path(edit.previous.__file__),c.OUT/'fit_probe.json',c.OUT/'shield_fit_final.json',c.old.SHIELD_SCENE,base.warrior.rb.MODEL_BLEND,base.warrior.rb.MODEL_DATA,c.old.prior.source.REFERENCE]
    frozen={str(p):base.sha(p) for p in paths}
    s=edit.setup();bow=s['stage'].kit['bow'];candidate_bow=bow.data;candidate_arrow=s['arrow'].data
    rows=json.loads((c.OUT/'fit_probe.json').read_text());assert len(rows)==32
    guards={o.name:c.old.prior.cloth.geometry_digest(o) for o in (base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],s['stage'].sc.horse_mesh,*s['shieldparts'])}
    mats={m.name:c.old.prior.r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    base.rs.setup_render(base.CFG,8);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    assert any(d.type=='OPTIX' for d in prefs.devices)
    for d in prefs.devices:d.use=d.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU'
    cam=base.hc.gk.ensure_camera('R65_Equipment_Review');images={};checks=[]
    folder='_probe' if probe else '_frames'
    def render(key,target,d,scale,res=(512,512)):
        base.hc.gk.aim_camera(cam,Vector(target),Vector(d),scale)
        path=OUT/folder/(key+'.png');path.parent.mkdir(parents=True,exist_ok=True)
        base.hc.gk.render_png(cam,path,res);images[str(path.relative_to(OUT))]=base.sha(path)
    for i in ([8,15,20,21,27,31] if probe else range(32)):
        f,r=edit.apply(s,i,rows)
        r['shield_contacts']=c.old.contacts(s)
        # All bone transforms are exact approved R63 input, not another fit.
        expected=c.r62.restore(s,c.old.apply(s,i),rows[i])
        r['approved_pose_matrix_error']=max(float(np.abs(np.array(f['pose'].m[n])-np.array(expected['pose'].m[n])).max()) for n in f['pose'].order)
        assert r['approved_pose_matrix_error']==0
        ids,pts=c.old.prior.source.source_hand_local(s['stage'])
        r['original_fist_error_m']=float(np.abs(pts-np.array(s['reference']['hand_local_coordinates'])).max())
        assert ids==s['reference']['ids'] and r['original_fist_error_m']<3e-6
        r['bow_source_geometry_unchanged']=bool(np.abs(np.array([v.co[:] for v in s['flex'].source.vertices])-s['flex'].coords).max()==0)
        assert r['bow_source_geometry_unchanged']
        # Shaft and feathers are untouched; only the head's material/vertices differ.
        def shaft_feathers(mesh):
            selected={k for p in mesh.polygons if p.material_index!=1 for k in p.vertices}
            assert len(selected)>30
            return np.array(sorted(tuple(mesh.vertices[k].co) for k in selected))
        before=shaft_feathers(s['source_arrow']);after=shaft_feathers(s['arrow'].data)
        assert before.shape==after.shape and np.abs(before-after).max()==0
        assert abs(r['string_error_m'])<2e-6 and r['centreline_length_error_m']<1e-10
        edit.apply(s,i,rows)
        for view,d in c.r62.VIEWS.items():render(f'{view}/{i+1:02d}',(0,-.25,1.9),d,1.85)
        # Native game's documented 57.37 px/m, never a resized close preview.
        render(f'native_sprite/{i+1:02d}',(0,-.10,1.50),base.hc.GAME_DIR,256/base.hc.GAME_PPM,(256,256))
        # Complaint-focused bow-side view: isolate unchanged placement in bow
        # space so limb deformation and arrowhead can be examined unoccluded.
        if i in (8,15,20,21,27,31):
            visibility={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'}
            keep={bow.name,s['string'].name,s['arrow'].name}
            for o in bpy.data.objects:
                if o.type=='MESH' and o.name not in keep:o.hide_render=True
            inv=f['bow_m'].inverted();matrices={o.name:o.matrix_world.copy() for o in (bow,s['string'],s['arrow'])}
            for o in (bow,s['string'],s['arrow']):o.matrix_world=inv@matrices[o.name]
            bpy.context.view_layer.update()
            render(f'equipment/{i+1:02d}',(0,-.12,0),(1,0,-.025),1.32)
            if i==20:
                bow.data=s['flex'].source;s['arrow'].data=s['source_arrow']
                base.br.replace_mesh(s['string'],base.warrior.string_path_mesh(f['bow_m'],f['nock']))
                for o in (bow,s['string'],s['arrow']):o.matrix_world=inv@matrices[o.name]
                render('before_equipment/21',(0,-.12,0),(1,0,-.025),1.32)
                bow.data=candidate_bow;s['arrow'].data=candidate_arrow
            for name,v in visibility.items():bpy.data.objects[name].hide_render=v
            for o in (bow,s['string'],s['arrow']):o.matrix_world=matrices[o.name]
            edit.apply(s,i,rows)
        checks.append(r);print('## R65 rendered',i+1,'bend',round(r['bend_parameter_deg'],2),'contacts',r['shield_contacts'],flush=True)
    assert all(c.old.prior.cloth.geometry_digest(bpy.data.objects[n])==h for n,h in guards.items())
    assert all(c.old.prior.r14.r6.material_signature(bpy.data.materials[n])==h for n,h in mats.items())
    assert all(base.sha(Path(p))==h for p,h in frozen.items())
    receipt=dict(source_hashes=frozen,protected_geometry=guards,checks=checks,frames=images,
        fixed_string_length_m=s['flex'].length,native_review_px_per_m=base.hc.GAME_PPM,shot_table=c.old.prior.shot.ba.SHOT_TABLE,shot_entry_ms=50,
        author_review='pending',installed=False,render_backend='native Blender Cycles OPTIX',
        scope='Equipment-only replay of approved R63 stationary shooting: recurves unrolled to one drawn arc, fixed grip and fixed string length; R64 arrowhead preserved. Full body, original fists, horse, shield, timing unchanged.',
        limits=['One relative aim; no moving shooting combinations.','Geometric bow solve, not force/dynamics simulation.','Sampled shield contacts, not continuous collision certification.','Native sprite proof uses documented GAME_PPM in a 256px ortho review, not installed production atlas.'])
    (OUT/('probe_receipt.json' if probe else 'review_receipt.json')).write_text(json.dumps(receipt,indent=2))
    print('## R65 complete',len(images),'native frames',flush=True)

if __name__=='__main__':main()
