"""First fitted-harness review, authentic Cycles, no source scene save/export."""
import sys,json,hashlib,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import rest_fidget_r28 as r28
import team_cloth_r29 as cloth
import horse_harness_r30 as harness
base,source,r14,r26,r23=r28.base,r28.source,r28.r14,r28.r26,r28.r23
OUT=base.ART/'border_rider/review/horse_harness_r30'
REFERENCE=Path('C:/Users/danjo/Downloads/images3.jpg')


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    ref=source.reference_snapshot();stage,originals,frozen=r14.prepare();source.validate_reference(stage,ref)
    prior=json.loads((HERE/'team_cloth_r29_receipt.json').read_text())
    frozen.update(prior['source_sha256'])
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    frames,_,_=r28.build(stage,originals,socket,.50)
    frames=[r28.gesture(stage,r28.synchronize_seat(stage,f)) for f in frames]
    r26.install_horse_samples(stage,frames);r23.apply(stage,frames[0],True)
    dye=cloth.install(stage,base);cloth.tint(dye,base,base.cs.RED)
    original_meshes={o.name:cloth.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    original_mats={m.name:r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes}
    # Fit against the true horse rest, then inverse-skin the fitted tack so its
    # animation comes from the horse's existing bones and unchanged source skin.
    stage.sc.horse_rest();bpy.context.view_layer.update()
    gear=harness.build(stage,base);harness.tint(gear,base,base.cs.RED)
    checks=[]
    for f in frames:
        r23.apply(stage,f,True);report=harness.apply(gear,stage,base,f)
        ids,points=source.source_hand_local(stage);assert ids==ref['ids']
        error=float(np.max(np.abs(points-np.array(ref['hand_local_coordinates']))));assert error<3e-6
        checks.append({'phase':f['p'],'source_fist_error_m':error,'seat':r28.seat_check(stage,f),
                       'rein_end_to_original_palm_socket_mm':report['ends_to_socket_mm']})
    r23.apply(stage,frames[0],True);harness.apply(gear,stage,base,frames[0])
    # Display mesh draping changes across poses; compare again at the same pose.
    for name,sha in original_meshes.items():assert cloth.geometry_digest(bpy.data.objects[name])==sha,name
    for name,sha in original_mats.items():assert r14.r6.material_signature(bpy.data.materials[name])==sha,name
    base.rs.setup_render(base.CFG,20);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('R30_Fitted_Tack_Review')
    views={'front':(0,1,-.15),'left':(-1,0,-.15),'right':(1,0,-.15),'back':(0,-1,-.15),'threequarter':(-1,1,-.20)}
    for label in ('before','red','blue'):
        hidden=label=='before';gear['harness'].hide_render=hidden;gear['reins'].hide_render=hidden
        rgb=base.cs.BLUE if label=='blue' else base.cs.RED
        cloth.tint(dye,base,rgb);harness.tint(gear,base,rgb)
        for view,d in views.items():
            base.hc.gk.aim_camera(cam,Vector((0,-.10,1.50)),Vector(d),3.35)
            base.hc.gk.render_png(cam,OUT/f'{label}_{view}.png',(576,576))
        base.hc.gk.aim_camera(cam,Vector((0,-1.03,1.52)),Vector((-1,1,-.12)),1.10)
        base.hc.gk.render_png(cam,OUT/f'{label}_head_close.png',(512,512))
        print('## R30 rendered',label,flush=True)
    cloth.tint(dye,base,base.cs.RED);harness.tint(gear,base,base.cs.RED)
    for f in frames:
        if f['p'] not in set(base.bid.IDLE_TABLE):continue
        r23.apply(stage,f,True);harness.apply(gear,stage,base,f)
        base.hc.gk.aim_camera(cam,Vector((0,-.45,1.50)),Vector((-1,1,-.20)),2.40)
        dest=OUT/'frames'/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
        base.hc.gk.render_png(cam,dest,(432,432))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    for p in (Path(__file__),Path(harness.__file__),HERE/'team_cloth_r29_receipt.json'):
        frozen[str(p.relative_to(base.REPO))]=base.sha(p)
    receipt={'operation':'Fit simple leather bridle, breast collar, rear strap, girth, brass buckles/bit rings and slack reins to unchanged horse; inverse-skin tack to existing horse rig.',
             'reference':str(REFERENCE),'reference_sha256':hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
             'harness_vertices':len(gear['harness'].data.vertices),'harness_faces':len(gear['harness'].data.polygons),'roles':gear['roles'],
             'bit_head_local':{str(k):list(v) for k,v in gear['bit_head_local'].items()},
             'source_sha256':frozen,'original_meshes':original_meshes,'original_materials':original_mats,
             'checks':checks,'idle_table':base.bid.IDLE_TABLE,'entry_duration_ms':150,
             'author_review':'pending: first harness fitting pass','installed':False,
             'coverage':'32 source-fist/seat checks, unchanged original geometry/weights/UVs/materials at same pose; 5 static angles, head close, 24-phase Cycles loop. Tack/body contacts, rein/kit clearance, skinning/stretch under gaits, physical rein dynamics and full eight-facings not certified. No source assembly save or game deployment.'}
    (OUT/'manifest.json').write_text(json.dumps(receipt,indent=2))
    (HERE/'horse_harness_r30_receipt.json').write_text(json.dumps(receipt,indent=2))
    print('## R30 finished',receipt['harness_vertices'],'vertices',flush=True)


if __name__=='__main__':main()
