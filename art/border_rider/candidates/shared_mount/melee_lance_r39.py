"""Existing two-thrust melee fitted to the current review assembly, not installed."""
import sys, json
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import shoot_directions_r36 as shot
base,source,r28,r14,r23=shot.base,shot.source,shot.r28,shot.r14,shot.r23
cloth,reins,ba=shot.cloth,shot.reins,shot.ba
OUT=base.ART/'border_rider/review/melee_lance_r39'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    probe='--probe' in sys.argv
    frozen=json.loads((HERE/'upright_selected_r34_receipt.json').read_text())['source_sha256']
    for p in (Path(__file__),Path(shot.__file__),Path(ba.__file__),base.br.DATA/'actions.json'):
        frozen[str(p.relative_to(base.REPO))]=base.sha(p)
    for rel,digest in frozen.items():assert base.sha(base.REPO/rel)==digest,rel
    reference=source.reference_snapshot()
    stage,originals,_=r14.prepare();source.validate_reference(stage,reference)
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    idle,_,_=r28.build(stage,originals,socket,.50)
    idle=[r28.gesture(stage,r28.synchronize_seat(stage,f)) for f in idle]
    r28.r26.install_horse_samples(stage,idle);rest=idle[0];r23.apply(stage,rest,True)
    dye=cloth.install(stage,base);cloth.tint(dye,base,base.cs.RED)
    protected={o.name:cloth.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    materials={m.name:r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    stage.sc.horse_rest();bpy.context.view_layer.update()
    gear=reins.rear.build(stage,base);reins.rear.r30.tint(gear,base,base.cs.RED)
    r23.apply(stage,rest,True)
    actor=shot.actor_from_stage(stage,rest)
    raw=json.loads((base.br.DATA/'actions.json').read_text())['states']['melee']['keys']
    keys={int(k):ba.clean(v) for k,v in raw.items()}
    actor.reins_hand=lambda S:S@rest['S'].inverted()@rest['pose'].m['hand_l']
    rb=rest['pose'].basis();rows=[]
    # This previews the existing full mounted-body choreography. Keep the
    # current relaxed shield-arm local profile instead of the retired reins hold.
    for phase in range(1,19):
        p,rep=actor.melee_pose(phase,rest['S'],keys)
        basis=p.basis()
        for n in p.subtree('clavicle_l'):basis[n]=rb[n].copy()
        p=base.br.Pose(stage.sc.rig).fk(basis)
        for side in ('l','r'):
            for n in source.digits(p,side):assert np.allclose(np.array(p.basis([n])[n]),np.eye(4),atol=4e-6),n
        spear=p.m['hand_r']@actor.sock_r@Matrix.Translation((0,0,-ba.SPEAR_GRIP))
        # Bow is stowed at the retained original left-hip case anchor; no hand
        # or mesh reshaping, and the retired box case remains hidden.
        bow=actor.case(p)@Matrix.Translation((0,0,-.28))
        rows.append({**rest,'p':phase,'pose':p,'rep':rep,'spear':spear,'bow_m':bow,'reins':[]})
    loops=base.br.hanging_strap([f['spear'] for f in rows]*2)[18:]
    for f,pts in zip(rows,loops):f['strap']=(pts,[Vector((0,0,1))]*len(pts))
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('BR_R39_LanceReview')
    checks=[]
    for f in rows:
        r23.apply(stage,f,True);reins.apply(gear,stage,base,f)
        shield=base.rr.carry_for('melee')
        bpy.context.view_layer.update()
        ids,points=source.source_hand_local(stage)
        assert ids==reference['ids']
        error=float(np.max(np.abs(points-np.array(reference['hand_local_coordinates']))));assert error<3e-6
        sc=stage.sc
        spear_grip=sc.tt.matrix_world@f['spear']@Vector((0,0,ba.SPEAR_GRIP))
        palm=sc.rig.matrix_world@f['pose'].m['hand_r']@actor.sock_r.translation
        grip_error=(spear_grip-palm).length;assert grip_error<3e-6
        pairs=base.bm.crossings([stage.kit['spear']],base.bm.tree_of([sc.horse_mesh]))
        body_pairs=ba.crossings_away([stage.kit['spear']],sc.body,spear_grip,.12)
        checks.append({'phase':f['p'],'left_original_fist_error_m':error,'right_spear_palm_error_m':grip_error,
                       'spear_horse_pairs':pairs,'spear_body_outside_12cm_grip_pairs':body_pairs,
                       'shield_contacts':base.rr.shield_crossings(shield),
                       'body_and_right_arm_solve':f['rep'],'seat':r28.seat_check(stage,f)})
        if probe and f['p'] not in (4,8,13,17):continue
        for view,d,turn in [('side',(-1,0,-.12),0),('front',(0,1,-.18),0),('game',base.hc.GAME_DIR,base.hc.facing_turn(1))]:
            # Full assembly renders as one object group. No independently
            # facing layers, no world-translation/orbit compositor here.
            sc.tt.matrix_world=Matrix.Rotation(turn,4,'Z')
            bpy.context.view_layer.update()
            base.hc.gk.aim_camera(cam,Vector((0,0,1.45)),Vector(d),4.7)
            dest=OUT/'frames'/view/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(480,480))
        sc.tt.matrix_world=Matrix.Identity(4);bpy.context.view_layer.update()
        print('## R39 phase',f['p'],'horse pairs',pairs,'body pairs',body_pairs,flush=True)
    r23.apply(stage,rest,True);reins.apply(gear,stage,base,rest)
    for name,digest in protected.items():assert cloth.geometry_digest(bpy.data.objects[name])==digest,name
    for name,digest in materials.items():assert r14.r6.material_signature(bpy.data.materials[name])==digest,name
    for rel,digest in frozen.items():assert base.sha(base.REPO/rel)==digest,rel
    report={'source_sha256':frozen,'protected_meshes':protected,'material_signatures':materials,'checks':checks,
            'cycle_ms':1800,'frame_ms':100,'probe':probe,'author_review':'pending','installed':False,
            'scope':'Existing two-thrust choreography, current horse and textured kit, original fist poses; current left shield-arm local hold. No geometry/material/source saves.',
            'reference':'Original CC0 Quaternius baked humanoid and horse source preserved. Existing local AI melee is the candidate, not a human motion reference.',
            'coverage':'18 poses: finger locals, left evaluated fist, right calibrated socket distance, spear/horse and source body outside grip, seat diagnostics. Three Cycles cameras. Shield/body, stowed bow clearance, continuous contacts and anatomical right-hand quality not certified.',
            'timing':'Existing Horse Archer 18-phase melee, four 40Hz updates per phase (1.8s); static carrier data, no live game trace.'}
    (OUT/('probe.json' if probe else 'manifest.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R39 complete',flush=True)

if __name__=='__main__':main()
