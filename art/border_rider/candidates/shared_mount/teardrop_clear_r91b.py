"""R91b: clear the larger teardrops of the horse's neck in the forward shot.

R91 found 85 cm, 1.00 m and 1.17 m fail only in the forward aim (1-3 of 8
phases): the shield tip enters the horse's neck while the bow arm reaches
forward. Pitch and face clearance alone did not clear it. This adds a grip
slide: the board moves toward its own top along the carrier's long axis (the
forearm grips lower on the board), equipment only. Same 64 samples per
candidate and the same zero-contact rule (bow, string, arrow, horse, torso,
legs/skirts) as R91. Forward is checked first; only forward-clear candidates
go on to the other seven aims. Preference: least slide, then pitch, then
clearance, so the shield stays as close to R90's position as possible.

    run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
        -Script art/border_rider/candidates/shared_mount/teardrop_clear_r91b.py -Tag border_rider_r91b_clear
"""
import sys,json,math,itertools
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import teardrop_option_r90 as kite
import teardrop_size_r91 as r91
bank,motion,base=kite.bank,kite.motion,kite.base
OUT=r91.OUT
HEIGHTS=r91.HEIGHTS
SLIDE=(0,.04,.08,.12,.16,.20)
PITCH=(0,6,12)
OUTWARD=(.04,.06,.08,.10)

def fit_root(s,root,board,height,pitch,outward,slide):
    # kite.fit_root plus a translation toward the board top (carrier +Y).
    inherited=s['shield'].matrix_world.to_3x3().col[0].length
    assert .55<inherited<.75
    span=max(v.co.z for v in board.data.vertices)-min(v.co.z for v in board.data.vertices)
    factor=height/(span*inherited)
    root.matrix_basis=Matrix.Translation(kite.PIVOT+Vector((0,slide/inherited,outward/inherited)))@Matrix.Rotation(math.radians(-pitch),4,'X')@Matrix.Scale(factor,4)@Matrix.Rotation(-math.pi/2,4,'X')@Matrix.Translation(-kite.ANCHOR)
    bpy.context.view_layer.update()
    return factor

def extent(board):
    zs=[(board.matrix_world@v.co).z for v in board.data.vertices]
    return min(zs),max(zs)

def main():
    s=motion.setup();idle=motion.r28.synchronize_seat(s['stage'],s['idle'][16])
    up=motion.upper(s,0);f,_=motion.combine(s,up,idle);motion.apply(s,f)
    horse=s['stage'].sc.horse_mesh;original=list(s['shieldparts'])
    protected_objects=(base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],horse,*original)
    guard=bank.c.old.prior.cloth.geometry_digest
    guards={o.name:guard(o) for o in protected_objects}
    signature=bank.c.old.prior.r14.r6.material_signature
    materials={m.name:signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    catalog=json.loads(kite.CATALOG.read_text())
    chi=next(e for e in catalog['entries'] if e['key']=='almond_kite/chi_rho_gold')
    r90=json.loads((kite.OUT/'fitting_parameters.json').read_text())['chosen']
    root,board,paint,_=kite.append_option(s,chi,**r90)
    # Direction check at the rest pose: slide must raise the tip.
    lo0,_=(fit_root(s,root,board,1.0,0,.06,0),extent(board))[1]
    lo1,_=(fit_root(s,root,board,1.0,0,.06,.10),extent(board))[1]
    assert lo1>lo0+.05,(lo0,lo1)
    rows=json.loads((bank.c.OUT/'fit_probe.json').read_text());frames=[]
    for j in range(32):
        frame,_=bank.rear.source.old.apply(s,j,rows)
        frames.append(bank.rear.approved.cache_source(s,bank.rear.source.correct(s,frame)))
    s['rear_curve']=bank.rear.approved.PoseCurve(frames)
    legs=[s['parts'][n] for n in ('leg_l','leg_r','skirt_l','skirt_r')]
    grid=[dict(height=h,pitch=p,outward=o,slide=d) for h,d,p,o in itertools.product(HEIGHTS,SLIDE,PITCH,OUTWARD)]
    results=[dict(parameters=c,maximum={k:0 for k in r91.KEYS},failed=[],checked_aims=[]) for c in grid]
    alive=list(results)
    for name,degrees,edit,_ in bank.AIMS:
        for t in r91.TIMES:
            up=edit.upper(s,t);f,_=edit.combine(s,up,idle);edit.apply(s,f)
            trees=motion.shield.prior.target_trees(s);trees['legs']=base.bm.tree_of(legs)
            for row in alive:
                fit_root(s,root,board,**row['parameters'])
                contacts=motion.shield.prior.contacts(s,trees)
                for key,value in contacts.items():row['maximum'][key]=max(row['maximum'][key],value)
                if any(contacts.values()):row['failed'].append(dict(aim=name,t=round(t,4),contacts=contacts))
        for row in alive:row['checked_aims'].append(name)
        alive=[row for row in alive if not row['failed']]
        print('## R91b checked',name,'remaining',len(alive),flush=True)
    assert all(guard(o)==guards[o.name] for o in protected_objects)
    assert all(signature(bpy.data.materials[name])==value for name,value in materials.items())
    chosen={}
    for h in HEIGHTS:
        passing=sorted((r for r in alive if r['parameters']['height']==h),
            key=lambda r:(r['parameters']['slide'],r['parameters']['pitch'],r['parameters']['outward']))
        row=passing[0] if passing else None
        if row:
            up=motion.upper(s,0);f,_=motion.combine(s,up,idle);motion.apply(s,f)
            fit_root(s,root,board,**row['parameters']);low,high=extent(board)
        chosen[f'{h:.2f}']=dict(parameters=row['parameters'] if row else None,passes=bool(row),
            passing_candidates=len(passing),rest_board_bottom_z=low if row else None,rest_board_top_z=high if row else None)
        print('## R91b height',h,'pass' if row else 'FAIL',row['parameters'] if row else None,len(passing),flush=True)
    up=motion.upper(s,0);f,_=motion.combine(s,up,idle);motion.apply(s,f)
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for device in prefs.devices:device.use=device.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('BR_R91b_Shield_Size')
    views={'quarter':(Vector((0,0,1.3)),Vector((-.6,.8,-.22)),3.3),
           'front':(Vector((0,-.2,1.35)),Vector((0,1,-.12)),3.1),
           'side':(Vector((0,-.2,1.35)),Vector((-1,0,-.12)),3.1)}
    images={}
    for key,row in chosen.items():
        if not row['passes']:continue
        fit_root(s,root,board,**row['parameters'])
        for view,(target,direction,distance) in views.items():
            path=OUT/f'teardrop_{key.replace(".","")}_{view}_r91b.png'
            base.hc.gk.aim_camera(cam,target,direction,distance)
            base.hc.gk.render_png(cam,path,(640,640));images[path.name]=base.sha(path)
    # The forward draw phase that failed in R91, at each passing fit.
    edit=bank.AIMS[0][2]
    for key,row in chosen.items():
        if not row['passes']:continue
        up=edit.upper(s,62/30);f,_=edit.combine(s,up,idle);edit.apply(s,f)
        fit_root(s,root,board,**row['parameters'])
        path=OUT/f'teardrop_{key.replace(".","")}_forward_draw_r91b.png'
        base.hc.gk.aim_camera(cam,Vector((0,-.4,1.3)),Vector((-.85,.5,-.1)),3.0)
        base.hc.gk.render_png(cam,path,(640,640));images[path.name]=base.sha(path)
    assert all(guard(o)==guards[o.name] for o in protected_objects)
    receipt=dict(round='R91b',reason='R91 larger sizes touched the horse neck in the forward shot',
        design='almond_kite/chi_rho_gold',source_sha256=chi['scene_sha256'],catalog_sha256=base.sha(kite.CATALOG),
        grid=dict(heights=HEIGHTS,slide_m=SLIDE,pitch_deg=PITCH,outward_m=OUTWARD),
        slide_direction='toward board top along carrier +Y; rest-pose tip rise verified',
        coverage=json.loads((OUT/'size_sweep_r91.json').read_text())['coverage'],
        chosen=chosen,candidates=results,images=images,arm_pose_changed=False,
        protected_geometry=guards,protected_geometry_preserved=True,protected_materials_preserved=True,
        author_review='pending',installed=False)
    (OUT/'clear_sweep_r91b.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R91b clearance sweep and renders written',len(images),flush=True)

if __name__=='__main__':main()
