"""Exact accepted Cataphract teardrop artwork on the Border Rider forearm."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import render_stationary_bank_r88 as bank
motion=bank.forward;base=motion.base
ROOT=HERE.parents[1];OUT=ROOT/'review/teardrop_option_r90'
CATALOG=ROOT.parent/'cataphract/shields/teardrop_review_catalog.json'
ANCHOR=Vector((.4332,-.0063,.2927))
PIVOT=Vector((0,-.017,-.007363))

def fit_root(s,root,board,height=.70,pitch=0,outward=0):
    inherited=s['shield'].matrix_world.to_3x3().col[0].length
    assert .55<inherited<.75
    span=max(v.co.z for v in board.data.vertices)-min(v.co.z for v in board.data.vertices)
    factor=height/(span*inherited)
    root.matrix_basis=Matrix.Translation(PIVOT+Vector((0,0,outward/inherited)))@Matrix.Rotation(math.radians(-pitch),4,'X')@Matrix.Scale(factor,4)@Matrix.Rotation(-math.pi/2,4,'X')@Matrix.Translation(-ANCHOR)
    bpy.context.view_layer.update()
    return factor

def append_option(s,entry,height=.70,pitch=0,outward=0):
    source=ROOT.parents[1]/entry['scene'];assert base.sha(source)==entry['scene_sha256']
    names=('Cataphract_Shield_Anchor','Cataphract_Variant_Board','Cataphract_Variant_Paint')
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        assert all(n in src.objects for n in names);dst.objects=list(names)
    root,board,paint=dst.objects
    for o in (root,board,paint):bpy.context.scene.collection.objects.link(o)
    root.parent=s['shield'];root.matrix_parent_inverse=Matrix.Identity(4)
    factor=fit_root(s,root,board,height,pitch,outward)
    for o in (board,paint):
        o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
    # Keep the verified original forearm straps; only replace the visible face/rim.
    old=s['shieldparts']
    for o in old[1:]:o.hide_render=True
    s['shieldparts']=[old[0],board,paint]
    root['role']='Border Rider alternate teardrop shield, fixed forearm fitting'
    return root,board,paint,dict(key=entry['key'],source=str(source),source_sha256=base.sha(source),
        physical_height_m=height,uniform_scale=factor,source_anchor=list(ANCHOR),
        extra_tip_out_pitch_deg=pitch,face_clearance_offset_m=outward,
        root_local_matrix=[list(r) for r in root.matrix_basis],arm_pose_changed=False,
        strap_source=old[0].name,team_field='Exact R36-depth donor material; fixed artwork remains non-team')

def main():
    OUT.mkdir(exist_ok=True);s=motion.setup();idle=motion.r28.synchronize_seat(s['stage'],s['idle'][16])
    up=motion.upper(s,0);f,carry=motion.combine(s,up,idle);motion.apply(s,f)
    original=list(s['shieldparts']);catalog=json.loads(CATALOG.read_text());assert len(catalog['entries'])==9
    protected_objects=(base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],
        s['stage'].sc.horse_mesh,*original)
    guard=bank.c.old.prior.cloth.geometry_digest
    guards={o.name:guard(o) for o in protected_objects}
    signature=bank.c.old.prior.r14.r6.material_signature
    materials={m.name:signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    chi=next(e for e in catalog['entries'] if e['key']=='almond_kite/chi_rho_gold')
    settings_path=OUT/'fitting_parameters.json'
    settings=json.loads(settings_path.read_text())['chosen'] if settings_path.exists() else dict(height=.70,pitch=0,outward=0)
    root,board,paint,receipt=append_option(s,chi,**settings)
    # R84 has a separate accepted rear key source; don't rotate the straight bank.
    rows=json.loads((bank.c.OUT/'fit_probe.json').read_text());frames=[]
    for j in range(32):
        frame,_=bank.rear.source.old.apply(s,j,rows)
        frames.append(bank.rear.approved.cache_source(s,bank.rear.source.correct(s,frame)))
    s['rear_curve']=bank.rear.approved.PoseCurve(frames)
    checks=[]
    for name,degrees,edit,_ in bank.AIMS:
        for t in (0,25/30,55/30,62/30,70/30,90/30,119/30,4):
            up=edit.upper(s,t);f,carry=edit.combine(s,up,idle);bow,fitting=edit.apply(s,f)
            result=edit.check(s,up,idle,f,carry,bow,fitting);result.update(aim=name)
            checks.append(result)
    assert all(guard(o)==guards[o.name] for o in protected_objects)
    assert all(signature(bpy.data.materials[name])==value for name,value in materials.items())
    receipt.update(checks=checks,protected_geometry_preserved=True,protected_materials_preserved=True,
        protected_geometry=guards,
        max_contacts={k:max(x['shield_contacts'][k] for x in checks) for k in checks[0]['shield_contacts']},
        full_action_clearance=False,coverage='64 representative native equipped poses across eight stationary aims; not exhaustive movement/cloth clearance',
        catalog_sha256=base.sha(CATALOG),author_review='pending',installed=False)
    (OUT/'fit_probe.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R90 representative contacts',receipt['max_contacts'],flush=True)
    if any(x['failures'] for x in checks):
        print('## R90 incomplete fit; retain diagnostic and do not promote',flush=True)
    up=motion.upper(s,0);f,_=motion.combine(s,up,idle);motion.apply(s,f)
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for device in prefs.devices:device.use=device.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('BR_R90_Shield_Review')
    images={}
    for view,d in {'front':(0,1,-.12),'side':(-1,0,-.12),'quarter':(-.6,.8,-.14)}.items():
        path=OUT/f'chi_rho_{view}.png';base.hc.gk.aim_camera(cam,Vector((0,-.2,1.75)),Vector(d),2.0)
        base.hc.gk.render_png(cam,path,(640,640));images[path.name]=base.sha(path)
    path=OUT/'chi_rho_full_mount.png'
    base.hc.gk.aim_camera(cam,Vector((0,0,1.3)),Vector((-.6,.8,-.22)),3.3)
    base.hc.gk.render_png(cam,path,(768,768));images[path.name]=base.sha(path)
    # Isolated catalog renders use the same confirmed rigid fitting and camera.
    for entry in catalog['entries']:
        if entry==chi:objects=(root,board,paint)
        else:
            for o in (root,board,paint):o.hide_render=True
            s['shieldparts']=original
            objects=append_option(s,entry,**settings)[:3];root,board,paint=objects
        base.hc.gk.aim_camera(cam,Vector((0,-.2,1.75)),Vector((-.6,.8,-.14)),2.0)
        path=OUT/(entry['key'].split('/')[-1]+'.png');base.hc.gk.render_png(cam,path,(512,512));images[path.name]=base.sha(path)
        for o in objects:o.hide_render=True
    receipt['images']=images;(OUT/'fit_probe.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R90 teardrop shape and nine exact accepted patterns rendered',flush=True)

if __name__=='__main__':main()
