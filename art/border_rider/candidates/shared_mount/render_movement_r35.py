"""Full-horse riding review, current kit; no source save, export or deployment."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import render_upright_selected_r34 as prior
r28,base,source,r14,r23=prior.r28,prior.base,prior.source,prior.r14,prior.r23
cloth,reins=prior.cloth,prior.reins
OUT=base.ART/'border_rider/review/movement_full_horse_r35'


def build(stage, rest):
    """Existing mounted gait body/seat solve, with current rigid arm/grip profile."""
    action='Horse_Gallop'
    rows=[]
    for k in range(32):
        hp,_=stage.horse_pose(action,k)
        horse_basis={b.name:b.matrix_basis.copy() for b in stage.sc.horse.pose.bones}
        S=base.br.saddle_frame(hp,stage.s0,stage.torso_rest)
        rows.append({'hp':hp,'horse_basis':horse_basis,'S':S,'action':action,'frame':k,'p':k})
    absorbs=base.br.absorb_pitch([f['S'] for f in rows])
    rb=rest['pose'].basis()
    arms=set(rest['pose'].subtree('clavicle_l')+rest['pose'].subtree('clavicle_r'))
    socket=rest['pose'].m['hand_l'].inverted()@rest['bow_m']
    for f,absorb in zip(rows,absorbs):
        body,rep=stage.rider.body(f['S'],absorb=absorb,digits={})
        basis=body.basis()
        for n in arms:basis[n]=rb[n].copy()
        p=base.br.Pose(stage.sc.rig).fk(basis)
        f.update({'pose':p,'rep':rep,'bow_m':p.m['hand_l']@socket,
                  'spear':p.m['spine_03']@rest['pose'].m['spine_03'].inverted()@rest['spear'],
                  'reins':[],'absorb_pitch_deg':math.degrees(absorb)})
        # Use actual horse/rider world frames, as in the accepted resting clip.
        f.update(r28.synchronize_seat(stage,f))
        f['strap']=base.br.strap_path(f['pose'],stage.kit['anchors'],f['spear'])
        actual=f['pose'].basis()
        for n in arms:assert np.allclose(np.array(actual[n]),np.array(rb[n]),atol=4e-6),n
    return rows


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((HERE/'upright_selected_r34_receipt.json').read_text())['source_sha256']
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    ref=source.reference_snapshot();stage,originals,_=r14.prepare();source.validate_reference(stage,ref)
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    idle,_,_=r28.build(stage,originals,socket,.50)
    idle=[r28.gesture(stage,r28.synchronize_seat(stage,f)) for f in idle]
    native_horse_pose=stage.horse_pose
    r28.r26.install_horse_samples(stage,idle);rest=idle[0];r23.apply(stage,rest,True)
    dye=cloth.install(stage,base);cloth.tint(dye,base,base.cs.RED)
    protected={o.name:cloth.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    materials={m.name:r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    stage.sc.horse_rest();bpy.context.view_layer.update()
    gear=reins.rear.build(stage,base);reins.rear.r30.tint(gear,base,base.cs.RED)
    stage.horse_pose=native_horse_pose
    frames=build(stage,rest);r28.r26.install_horse_samples(stage,frames)
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('BR_R35_FullHorseMovement')
    checks=[];probe='--probe' in sys.argv
    for f in frames:
        if probe and f['p'] not in (0,8,16,24):continue
        r23.apply(stage,f,True);joins,paths=reins.apply(gear,stage,base,f)
        ids,points=source.source_hand_local(stage);assert ids==ref['ids']
        error=float(np.max(np.abs(points-np.array(ref['hand_local_coordinates']))));assert error<3e-6
        contacts=r14.contacts(stage);arm=r14.r9.r8.r7.contacts(r14.r9.r8.r7.selection())
        bad={k:v for k,v in contacts.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs' and v}
        assert not bad and arm['forearm_body_pairs']==0,(f['p'],bad,arm)
        seat=r28.seat_check(stage,f);rein_report=reins.checks(gear,stage,base,paths)
        assert rein_report['full_horse_triangle_crossings']==0
        checks.append({'phase':f['p'],'source_fist_error_m':error,'contacts':contacts,
                       'arm_body':arm,'seat':seat,'reins':rein_report,'rear_joins':joins,
                       'leg_solve':f['rep'],'joint_metrics':r28.r26.r25.r22.joint_metrics(f['pose'])})
        for view,d in [('side',(-1,0,-.10)),('game',base.hc.GAME_DIR)]:
            stage.sc.tt.rotation_euler.z=base.hc.facing_turn(1) if view=='game' else 0
            bpy.context.view_layer.update()
            # Fixed camera includes full hooves, tail, rider and spear, every phase.
            base.hc.gk.aim_camera(cam,Vector((0,0,1.60)),Vector(d),4.10)
            dest=OUT/'frames'/view/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(512,512))
            stage.sc.tt.rotation_euler.z=0;bpy.context.view_layer.update()
        print('## R35 checked/rendered phase',f['p'],flush=True)
    # Compare regenerated outfit at identical relaxed neutral, not a gait pose.
    r28.r26.install_horse_samples(stage,idle);r23.apply(stage,rest,True)
    reins.apply(gear,stage,base,rest)
    for name,sha in protected.items():assert cloth.geometry_digest(bpy.data.objects[name])==sha,name
    for name,sha in materials.items():assert r14.r6.material_signature(bpy.data.materials[name])==sha,name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    out={'operation':'Existing gallop/seat body recipe fitted to current R25/R28 arm profile, R29 textiles and R32 harness; full horse review.',
         'source_sha256':frozen,'protected_meshes':protected,'material_signatures':materials,
         'checks':checks,'cycle_ms':800,'samples':32,'frame_ms':25,
         'timing':'0.8 s inferred from static Horse Archer carrier constants; no live trace. Combined geometry preview, not the asynchronous native two-layer/x display.',
         'horse_action':'Horse_Gallop (Kenchoo_Proof_Gallop_Registered from private composite)',
         'reference':'Original CC0 horse gait retargeted to Kenchoo mount; original baked fist source. Existing AI mounted body recipe is a candidate, not a certified human animation reference.',
         'scope':'Current kit and relaxed arm/wrist/finger local profile retained. R34 attentive and R28 rest unchanged. No material or mesh edits.',
         'coverage':'32 sampled poses including alternate samples, fists/grips, forearm/bow/reins contacts, evaluated seat, source mesh/material hashes. Two full-horse camera loops. Continuous contacts, gait transitions, every facing, hoof lock and native split-layer export untested.',
         'author_review':'pending','installed':False,'probe':probe}
    (OUT/('probe.json' if probe else 'manifest.json')).write_text(json.dumps(out,indent=2),encoding='utf-8')
    print('## R35 complete',len(checks),'samples',flush=True)


if __name__=='__main__':main()
