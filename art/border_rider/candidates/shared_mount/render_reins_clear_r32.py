"""Rein width/neck-clearance correction, actual Cycles review, no deployment."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rest_fidget_r28 as r28
import team_cloth_r29 as cloth
import reins_clear_r32 as reins
base,source,r14,r26,r23=r28.base,r28.source,r28.r14,r28.r26,r28.r23
OUT=base.ART/'border_rider/review/reins_clear_r32'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((HERE/'rear_saddle_r31_receipt.json').read_text())['source_sha256']
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    ref=source.reference_snapshot();stage,originals,_=r14.prepare();source.validate_reference(stage,ref)
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    frames,_,_=r28.build(stage,originals,socket,.50)
    frames=[r28.gesture(stage,r28.synchronize_seat(stage,f)) for f in frames]
    r26.install_horse_samples(stage,frames);r23.apply(stage,frames[0],True)
    dye=cloth.install(stage,base);cloth.tint(dye,base,base.cs.RED)
    protected={o.name:cloth.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    stage.sc.horse_rest();bpy.context.view_layer.update()
    state=reins.rear.build(stage,base);reins.rear.r30.tint(state,base,base.cs.RED)
    harness_sha=cloth.geometry_digest(state['harness'])
    checks=[]
    for f in frames:
        r23.apply(stage,f,True)
        joins,paths=reins.apply(state,stage,base,f)
        row={'phase':f['p'],'rear_joins':joins,'reins':reins.checks(state,stage,base,paths),'seat':r28.seat_check(stage,f)}
        checks.append(row)
        print('## R32 check',f['p'],row['reins'],flush=True)
    r23.apply(stage,frames[0],True);reins.apply(state,stage,base,frames[0])
    for name,sha in protected.items():assert cloth.geometry_digest(bpy.data.objects[name])==sha,name
    assert cloth.geometry_digest(state['harness'])==harness_sha
    base.rs.setup_render(base.CFG,20);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('R32_Rein_Review')
    views={'left':(-1,0,-.15),'right':(1,0,-.15),'front':(0,1,-.18),'threequarter':(-1,1,-.22)}
    for label in ('before','after'):
        r23.apply(stage,frames[0],True)
        if label=='before':reins.rear.apply(state,stage,base,frames[0])
        else:reins.apply(state,stage,base,frames[0])
        for view,direction in views.items():
            base.hc.gk.aim_camera(cam,Vector((0,-.73,1.48)),Vector(direction),1.65)
            base.hc.gk.render_png(cam,OUT/f'{label}_{view}.png',(576,576))
            print('## R32 render',label,view,flush=True)
    for f in frames:
        if f['p'] not in set(base.bid.IDLE_TABLE):continue
        r23.apply(stage,f,True);reins.apply(state,stage,base,f)
        base.hc.gk.aim_camera(cam,Vector((0,-.73,1.48)),Vector((-1,1,-.22)),1.65)
        dest=OUT/'frames'/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
        base.hc.gk.render_png(cam,dest,(384,384))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    for p in (Path(__file__),Path(reins.__file__),HERE/'rear_saddle_r31_receipt.json'):frozen[str(p.relative_to(base.REPO))]=base.sha(p)
    receipt={'operation':'Double rein width to 32 mm, thickness 6 mm; face leather straps sideways and route full sections clear of actual posed neck.',
             'source_sha256':frozen,'protected_meshes':protected,'harness_sha':harness_sha,'checks':checks,
             'idle_table':base.bid.IDLE_TABLE,'entry_duration_ms':150,'author_review':'pending','installed':False,
             'coverage':'32 poses with nonempty neck region, actual triangle crossings and sampled signed neck clearance. All original meshes and harness fingerprints preserved. Four matched Cycles angles and 24-phase idle loop. Halfway samples, gait/kit/body contacts and physics remain untested.'}
    (HERE/'reins_clear_r32_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    (OUT/'manifest.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R32 complete',flush=True)


if __name__=='__main__':main()
