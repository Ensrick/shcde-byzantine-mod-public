"""Before vs upright selected static stance, eight actual Cycles views; no runtime change."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import rest_fidget_r28 as r28
import team_cloth_r29 as cloth
import reins_clear_r32 as reins
import selected_stance_r33 as ready
import upright_selected_r34 as upright
base,source,r14,r26,r23=r28.base,r28.source,r28.r14,r28.r26,r28.r23
OUT=base.ART/'border_rider/review/upright_selected_r34'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((HERE/'reins_clear_r32_receipt.json').read_text())['source_sha256']
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    ref=source.reference_snapshot();stage,originals,_=r14.prepare();source.validate_reference(stage,ref)
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    frames,_,_=r28.build(stage,originals,socket,.50)
    frames=[r28.gesture(stage,r28.synchronize_seat(stage,f)) for f in frames]
    r26.install_horse_samples(stage,frames);relaxed=frames[0];r23.apply(stage,relaxed,True)
    dye=cloth.install(stage,base);cloth.tint(dye,base,base.cs.RED)
    protected={o.name:cloth.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    stage.sc.horse_rest();bpy.context.view_layer.update();gear=reins.rear.build(stage,base);reins.rear.r30.tint(gear,base,base.cs.RED)
    before,prior_report=ready.frame(stage,relaxed)
    selected,report=upright.frame(stage,before)
    def apply(f):
        r23.apply(stage,f,True);joins,paths=reins.apply(gear,stage,base,f)
        ids,points=source.source_hand_local(stage);assert ids==ref['ids']
        error=float(np.max(np.abs(points-np.array(ref['hand_local_coordinates']))));assert error<3e-6
        contacts=r14.contacts(stage);arm=r14.r9.r8.r7.contacts(r14.r9.r8.r7.selection())
        bad={k:v for k,v in contacts.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs' and v}
        assert not bad and arm['forearm_body_pairs']==0,(bad,arm)
        return {'fist_error_m':error,'contacts':contacts,'arm_body':arm,'seat':r28.seat_check(stage,f),
                'reins':reins.checks(gear,stage,base,paths),'rear_joins':joins}
    checks={'relaxed':apply(relaxed),'before':apply(before),'after':apply(selected)}
    # Display garment is re-draped into each pose by the existing helper.
    # Compare the protected geometry at the same neutral pose, not two poses.
    apply(relaxed)
    for name,sha in protected.items():assert cloth.geometry_digest(bpy.data.objects[name])==sha,name
    base.rs.setup_render(base.CFG,20);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R34_Selected_Stance')
    for label,f in [('before',before),('after',selected)]:
        apply(f)
        for view,d in {'front':(0,1,-.15),'left':(-1,0,-.15),'right':(1,0,-.15),'threequarter':(-1,1,-.20)}.items():
            base.hc.gk.aim_camera(cam,Vector((0,-.35,1.76)),Vector(d),1.90)
            base.hc.gk.render_png(cam,OUT/f'{label}_{view}.png',(576,576))
            print('## R34 render',label,view,flush=True)
        for facing in range(8):
            angle=math.tau*facing/8;d=Vector((math.cos(angle),math.sin(angle),-.20))
            base.hc.gk.aim_camera(cam,Vector((0,-.10,1.5)),d,3.35)
            base.hc.gk.render_png(cam,OUT/f'{label}_facing{facing}.png',(432,432))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    for p in (Path(__file__),Path(ready.__file__),Path(upright.__file__),HERE/'selected_stance_r33_receipt.json',HERE/'reins_clear_r32_receipt.json'):frozen[str(p.relative_to(base.REPO))]=base.sha(p)
    receipt={'operation':'Upright selected stance layered on R33; approved relaxed idle preserved.',
             'source_sha256':frozen,'protected_meshes':protected,'stance':report,'checks':checks,
             'author_review':'pending','installed':False,
             'runtime':'Not wired. Horse Archer has one native idle (state1); selection needs exact-tag, two-layer render routing, without changing shooting/AI states.',
             'coverage':'Two static poses with fist/joint/grip/body/bow/rein checks; four matched close views and eight static facings. No transition animation or other action certification.'}
    (HERE/'upright_selected_r34_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    (OUT/'manifest.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R34 complete',json.dumps(report['corrections']),flush=True)


if __name__=='__main__':main()
