"""R90b: re-render the Chi-Rho gallery tile that R90 left without a shield.

R90's catalog loop hid the Chi-Rho objects while rendering the first tile, then
on the Chi-Rho turn rendered the variables left from the previous tile (already
hidden), so chi_rho_gold.png shows only the forearm strap. This renders the
Chi-Rho tile again with the same fitting, pose, lights and camera, plus one
control tile (chevrons_white) to compare against R90's file. R90 outputs and
receipts are not rewritten.
"""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import teardrop_option_r90 as r90
bank,motion,base,OUT=r90.bank,r90.motion,r90.base,r90.OUT
TILES=('almond_kite/chi_rho_gold','almond_kite/chevrons_white')

def main():
    s=motion.setup();idle=motion.r28.synchronize_seat(s['stage'],s['idle'][16])
    up=motion.upper(s,0);f,_=motion.combine(s,up,idle);motion.apply(s,f)
    original=list(s['shieldparts']);catalog=json.loads(r90.CATALOG.read_text())
    protected_objects=(base.warrior._STATE['source'],bpy.data.objects[base.warrior.ARMS],
        s['stage'].sc.horse_mesh,*original)
    guard=bank.c.old.prior.cloth.geometry_digest
    guards={o.name:guard(o) for o in protected_objects}
    signature=bank.c.old.prior.r14.r6.material_signature
    materials={m.name:signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    settings=json.loads((OUT/'fitting_parameters.json').read_text())['chosen']
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for device in prefs.devices:device.use=device.type=='OPTIX'
    bpy.context.scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('BR_R90b_Shield_Review')
    images={};fits={}
    for key in TILES:
        entry=next(e for e in catalog['entries'] if e['key']==key)
        s['shieldparts']=original
        root,board,paint,receipt=r90.append_option(s,entry,**settings)
        assert not any(o.hide_render for o in (board,paint)),key
        fits[key]=dict(uniform_scale=receipt['uniform_scale'],root_local_matrix=receipt['root_local_matrix'])
        base.hc.gk.aim_camera(cam,Vector((0,-.2,1.75)),Vector((-.6,.8,-.14)),2.0)
        path=OUT/(key.split('/')[-1]+'_r90b.png');base.hc.gk.render_png(cam,path,(512,512))
        images[path.name]=base.sha(path)
        for o in (root,board,paint):o.hide_render=True
    assert all(guard(o)==guards[o.name] for o in protected_objects)
    assert all(signature(bpy.data.materials[name])==value for name,value in materials.items())
    (OUT/'chi_tile_r90b_receipt.json').write_text(json.dumps(dict(
        reason='R90 gallery loop rendered hidden objects for the Chi-Rho tile',
        superseded='chi_rho_gold.png',control='chevrons_white_r90b.png vs chevrons_white.png',
        fitting=settings,fits=fits,images=images,catalog_sha256=base.sha(r90.CATALOG),
        protected_geometry_preserved=True,protected_materials_preserved=True,
        new_motion=False,author_review='pending',installed=False),indent=2),encoding='utf-8')
    print('## R90b Chi-Rho and control tiles rendered',images,flush=True)

if __name__=='__main__':main()
