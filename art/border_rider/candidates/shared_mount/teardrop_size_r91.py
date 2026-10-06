"""R91: larger Cataphract teardrop sizes on the Border Rider (author: "too small").

R90 only searched 67-70 cm face heights, so 70 cm was the largest size tried,
not a chosen look. The Cataphract carries this exact shield at 1.17 m
(measure_teardrop_r91.py, same Kenchoo horse scale). This sweeps 0.85, 1.00
and 1.17 m on the same forearm carrier and donor anchor as R90, with bounded
tip-out pitch and face clearance only: the approved rider pose, fists, bow,
horse and materials are protected. Contacts add the rider's legs and skirts,
which R90 did not test and a longer shield reaches. 64 samples per candidate:
eight stationary aims x eight phases (R90 fit_probe coverage). 70 cm is
re-checked under the same rule for the side-by-side review.

    run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
        -Script art/border_rider/candidates/shared_mount/teardrop_size_r91.py -Tag border_rider_r91_size
"""
import sys,json,itertools
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import teardrop_option_r90 as kite
bank,motion,base=kite.bank,kite.motion,kite.base
OUT=kite.ROOT/'review/teardrop_size_r91'
HEIGHTS=(.85,1.00,1.17)
PITCH=(0,6,12,18)
OUTWARD=(.04,.06,.08,.10,.12)
TIMES=(0,25/30,55/30,62/30,70/30,90/30,119/30,4)
KEYS=('bow','string','arrow','horse','torso','legs')

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    measure=json.loads((OUT/'cataphract_teardrop_measure.json').read_text())
    s=motion.setup();idle=motion.r28.synchronize_seat(s['stage'],s['idle'][16])
    up=motion.upper(s,0);f,_=motion.combine(s,up,idle);motion.apply(s,f)
    horse=s['stage'].sc.horse_mesh
    donor_horse=dict(measure['tallest_meshes']).get('Kenchoo_Body_CC0_Gaits_PROOF')
    scale_check=dict(border_rider_horse_height_m=horse.dimensions.z,cataphract_scene_horse_height_m=donor_horse)
    original=list(s['shieldparts'])
    protected_objects=(base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],horse,*original)
    guard=bank.c.old.prior.cloth.geometry_digest
    guards={o.name:guard(o) for o in protected_objects}
    signature=bank.c.old.prior.r14.r6.material_signature
    materials={m.name:signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    catalog=json.loads(kite.CATALOG.read_text())
    chi=next(e for e in catalog['entries'] if e['key']=='almond_kite/chi_rho_gold')
    r90=json.loads((kite.OUT/'fitting_parameters.json').read_text())['chosen']
    root,board,paint,_=kite.append_option(s,chi,**r90)
    rows=json.loads((bank.c.OUT/'fit_probe.json').read_text());frames=[]
    for j in range(32):
        frame,_=bank.rear.source.old.apply(s,j,rows)
        frames.append(bank.rear.approved.cache_source(s,bank.rear.source.correct(s,frame)))
    s['rear_curve']=bank.rear.approved.PoseCurve(frames)
    legs=[s['parts'][n] for n in ('leg_l','leg_r','skirt_l','skirt_r')]
    candidates=[dict(height=.70,pitch=r90['pitch'],outward=r90['outward'])]
    candidates+=[dict(height=h,pitch=p,outward=o) for h,p,o in itertools.product(HEIGHTS,PITCH,OUTWARD)]
    results=[dict(parameters=c,maximum={k:0 for k in KEYS},failed_samples=0,failed_aims=[]) for c in candidates]
    for name,degrees,edit,_ in bank.AIMS:
        for t in TIMES:
            up=edit.upper(s,t);f,_=edit.combine(s,up,idle);edit.apply(s,f)
            trees=motion.shield.prior.target_trees(s);trees['legs']=base.bm.tree_of(legs)
            for row in results:
                kite.fit_root(s,root,board,**row['parameters'])
                contacts=motion.shield.prior.contacts(s,trees)
                for key,value in contacts.items():row['maximum'][key]=max(row['maximum'][key],value)
                if any(contacts.values()):
                    row['failed_samples']+=1
                    if name not in row['failed_aims']:row['failed_aims'].append(name)
        print('## R91 size sweep checked',name,flush=True)
    assert all(guard(o)==guards[o.name] for o in protected_objects)
    assert all(signature(bpy.data.materials[name])==value for name,value in materials.items())
    chosen={}
    for h in (.70,)+HEIGHTS:
        rows_h=[r for r in results if r['parameters']['height']==h]
        passing=sorted((r for r in rows_h if r['failed_samples']==0),
            key=lambda r:(r['parameters']['pitch'],r['parameters']['outward']))
        best=passing[0] if passing else min(rows_h,key=lambda r:(r['failed_samples'],sum(r['maximum'].values())))
        chosen[f'{h:.2f}']=dict(parameters=best['parameters'],passes=bool(passing),passing_candidates=len(passing),
            failed_samples=best['failed_samples'],failed_aims=best['failed_aims'],maximum=best['maximum'])
        print('## R91 height',h,'pass' if passing else 'FAIL',best['parameters'],best['maximum'],flush=True)
    # Review renders: the R90 rest pose and lights, framed for the full 1.17 m board.
    up=motion.upper(s,0);f,_=motion.combine(s,up,idle);motion.apply(s,f)
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for device in prefs.devices:device.use=device.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('BR_R91_Shield_Size')
    views={'quarter':(Vector((0,0,1.3)),Vector((-.6,.8,-.22)),3.3),
           'front':(Vector((0,-.2,1.35)),Vector((0,1,-.12)),3.1),
           'side':(Vector((0,-.2,1.35)),Vector((-1,0,-.12)),3.1)}
    images={}
    for key,row in chosen.items():
        kite.fit_root(s,root,board,**row['parameters'])
        for view,(target,direction,distance) in views.items():
            path=OUT/f'teardrop_{key.replace(".","")}_{view}.png'
            base.hc.gk.aim_camera(cam,target,direction,distance)
            base.hc.gk.render_png(cam,path,(640,640));images[path.name]=base.sha(path)
    assert all(guard(o)==guards[o.name] for o in protected_objects)
    receipt=dict(round='R91',reason='Author 2026-10-05: "That teardrop shield is too small"',
        design='almond_kite/chi_rho_gold',source=str(Path(chi['scene'])),source_sha256=chi['scene_sha256'],
        catalog_sha256=base.sha(kite.CATALOG),r90_fit=r90,cataphract_carried=dict(
            face_height_m=measure['carried_face_height_m'],face_width_m=measure['carried_face_width_m']),
        scale_check=scale_check,grid=dict(heights=HEIGHTS,pitch_deg=PITCH,outward_m=OUTWARD),
        coverage='64 native equipped poses per candidate: eight stationary aims x eight phases; zero contact required '
            'against bow, string, arrow, horse, torso and legs/skirts. Not riding aims, gaits, melee, deaths or cloth.',
        chosen=chosen,candidates=results,images=images,arm_pose_changed=False,
        protected_geometry=guards,protected_geometry_preserved=True,protected_materials_preserved=True,
        author_review='pending',installed=False)
    (OUT/'size_sweep_r91.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R91 size sweep and renders written',len(images),flush=True)

if __name__=='__main__':main()
