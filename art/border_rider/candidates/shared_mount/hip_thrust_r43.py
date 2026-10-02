"""Separate mounted palm-down thrust review; preserve R40 and production art."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import melee_lance_r39 as old
import melee_free_reins_r40 as free
import underhand_lance_r41 as rejected
base,source,r28,r14,r23=old.base,old.source,old.r28,old.r14,old.r23
cloth,reins,shot,ba=old.cloth,old.reins,old.shot,old.ba
OUT=base.ART/'border_rider/review/hip_thrust_r43'
# One complete action, not a retimed export of the native two-hit table.
# Time, torso twist/lean, and grip trajectory in the existing saddle frame.
KEYS={
 0.00:dict(twist=0,lean=4,spear=((-0.42,.10,.18),6,4)),
 0.23:dict(twist=-10,lean=3,spear=((-0.42,.20,.18),2,4)),
 0.36:dict(twist=-4,lean=5,spear=((-0.42,.12,.18),4,4)),
 0.52:dict(twist=14,lean=10,spear=((-0.42,-.20,.21),6,4)),
 0.60:dict(twist=13,lean=9,spear=((-0.42,-.18,.21),6,4)),
 0.86:dict(twist=0,lean=4,spear=((-0.42,.10,.18),6,4)),
 1.00:dict(twist=0,lean=4,spear=((-0.42,.10,.18),6,4)),
}

def body(actor,rest,t):
    a,b,w=ba.bracket(KEYS,t);x,y=KEYS[a],KEYS[b]
    spec={'twist':x['twist']+(y['twist']-x['twist'])*w,
          'lean':x['lean']+(y['lean']-x['lean'])*w,
          'spear':(tuple(v+(u-v)*w for v,u in zip(x['spear'][0],y['spear'][0])),
                   x['spear'][1]+(y['spear'][1]-x['spear'][1])*w,4)}
    p,rep=actor.rider.body(rest['S'],lean=spec['lean'],twist=spec['twist'],look=(0,4),digits={})
    basis=p.basis();rb=rest['pose'].basis()
    for n in p.subtree('clavicle_l'):basis[n]=rb[n].copy()
    return base.br.Pose(actor.sc.rig).fk(basis),rep,spec

def solve(actor,rest,t,roll,swivel):
    p,rep,spec=body(actor,rest,t)
    spear=actor.spear_frame(rest['S'],spec['spear'],roll)
    hand=spear@Matrix.Translation((0,0,ba.SPEAR_GRIP))@actor.sock_r.inverted()
    rep['arm_r']=actor.rider._arm(p,'r',hand,rest['S'].to_3x3(),swivel)
    # Actual source landmark vectors, not wrist-origin substitutes for the grip.
    palm_normal=(p.m['hand_r'].to_3x3()@actor.rider.palm_r).normalized()
    thumb=(p.head('thumb_03_r')-p.head('thumb_01_r')).normalized()
    shaft=spear.to_3x3().col[2].normalized()
    upper=(p.head('lowerarm_r')-p.head('upperarm_r')).normalized()
    palm=p.m['hand_r']@actor.sock_r.translation
    wrist_gap=(p.head('hand_r')-palm).cross(shaft).length
    extra={'palm_center_m':list(palm),'grip_above_pelvis_m':palm.z-p.head('pelvis').z,'shaft_axis_to_wrist_m':wrist_gap,'upperarm_down_angle_deg':math.degrees(upper.angle(Vector((0,0,-1)))), 'palm_normal_up_dot':palm_normal.z,'thumb_forward_dot':thumb.dot(shaft),
           'elbow_outward_m':p.head('upperarm_r').x-p.head('lowerarm_r').x,
           'elbow_above_grip_m':p.head('lowerarm_r').z-(p.m['hand_r']@actor.sock_r.translation).z}
    return p,rep,spear,extra

def choose(actor,rest):
    # Fixed fitting selected from the hip key-pose probes, not a new automatic
    # solution on every render. Tilt the rigid haft line inside the original
    # cup; retain its palm center and all digit-local transforms.
    original=actor.sock_r.copy()
    tilted=Matrix.Rotation(math.radians(45),4,'X')@original
    tilted.translation=original.translation
    actor.sock_r=tilted
    roll,swivel=240,-180
    rows=[solve(actor,rest,t,roll,swivel) for t in (0,.23,.36,.52,.60,.86)]
    wrist=max(r['arm_r']['wrist_deg'] for p,r,s,e in rows)
    up=max(e['palm_normal_up_dot'] for p,r,s,e in rows)
    down=max(e['upperarm_down_angle_deg'] for p,r,s,e in rows[:3])
    choice=(None,roll,swivel,wrist,up,False,down)
    print('## R43 fixed hip fitting',choice,flush=True)
    return choice

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    probe='--probe' in sys.argv
    arm_proof='--arm-proof' in sys.argv
    frozen=json.loads((HERE/'upright_selected_r34_receipt.json').read_text())['source_sha256']
    for path in (Path(__file__),Path(rejected.__file__),Path(old.__file__),Path(free.__file__),Path(shot.__file__),Path(ba.__file__)):
        frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    for rel,digest in frozen.items():assert base.sha(base.REPO/rel)==digest,rel
    ref=source.reference_snapshot();stage,originals,_=r14.prepare();source.validate_reference(stage,ref)
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    idle,_,_=r28.build(stage,originals,socket,.50)
    idle=[r28.gesture(stage,r28.synchronize_seat(stage,f)) for f in idle]
    r28.r26.install_horse_samples(stage,idle);rest=idle[0];r23.apply(stage,rest,True)
    dye=cloth.install(stage,base);cloth.tint(dye,base,base.cs.RED)
    protected={o.name:cloth.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    materials={m.name:r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    stage.sc.horse_rest();bpy.context.view_layer.update()
    gear=reins.rear.build(stage,base);reins.rear.r30.tint(gear,base,base.cs.RED)
    r23.apply(stage,rest,True);actor=shot.actor_from_stage(stage,rest)
    # User correction: lower the whole weapon arm and draw back from the hip.
    # Palm down remains explicit. Only the connected right chain and rigid
    # shaft fitting change; the original cupped finger geometry is protected.
    print('## R43 source landmarks', {n:list(rest['pose'].head(n)) for n in ('pelvis','upperarm_r','lowerarm_r','hand_r')},'S',list(rest['S'].translation),flush=True)
    choice=choose(actor,rest);_,roll,swivel,*_=choice
    if '--solve-only' in sys.argv:
        metrics=[]
        for i in range(73):
            p,r,s,e=solve(actor,rest,i/72,roll,swivel)
            metrics.append({'i':i,'arm':r['arm_r'],'profile':e})
        path=OUT/'_work/solve.json';path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps({'choice':choice,'rows':metrics},indent=2))
        print('## SOLVE ONLY',choice, 'min elbow out',min(e['profile']['elbow_outward_m'] for e in metrics),flush=True)
        return
    rows=[]
    for i in range(73):
        p,rep,spear,extra=solve(actor,rest,i/72,roll,swivel)
        assert rep['arm_r']['short_mm']<.1,(i,rep['arm_r'])
        assert rep['arm_r']['wrist_deg']<40,(i,rep['arm_r'])
        assert extra['palm_normal_up_dot']<-.65,(i,extra)
        # Draw-back stays low; extension is allowed to travel forward while
        # the grip remains at belt height. These are candidate checks, not
        # a replacement for the visible elbow/wrist review.
        assert extra['upperarm_down_angle_deg']<(45 if i/72<=.36 else 75),(i,extra)
        assert extra['elbow_outward_m']>.01,(i,extra)
        assert extra['grip_above_pelvis_m']<.15,(i,extra)
        assert extra['shaft_axis_to_wrist_m']>.075,(i,extra)
        baseline,_,_=rejected.body(actor,rest,i/72)
        changed=set(p.subtree('clavicle_r'))
        for n in p.order:
            if n not in changed:assert np.allclose(np.array(p.m[n]),np.array(baseline.m[n]),atol=3e-6),(i,n)
        lengths={}
        for side in ('l','r'):
            for a,b in (('upperarm','lowerarm'),('lowerarm','hand')):
                actual=(p.head(a+'_'+side)-p.head(b+'_'+side)).length
                expected=(actor.rider.pose0.head(a+'_'+side)-actor.rider.pose0.head(b+'_'+side)).length
                assert abs(actual-expected)<4e-6,(i,side,a,actual,expected)
                lengths[a+'_'+side]=actual
        for side in ('l','r'):
            for n in source.digits(p,side):assert np.allclose(np.array(p.basis([n])[n]),np.eye(4),atol=4e-6),n
        rows.append({**rest,'p':i,'t':i/72,'pose':p,'rep':rep,'spear':spear,
                     'bow_m':actor.case(p)@Matrix.Translation((0,0,-.28)),'reins':[],'grip_profile':extra,'arm_segment_lengths_m':lengths})
    for n in rows[0]['pose'].order:assert np.allclose(np.array(rows[0]['pose'].m[n]),np.array(rows[-1]['pose'].m[n]),atol=3e-6),n
    loops=base.br.hanging_strap([f['spear'] for f in rows[:-1]]*2)[72:]
    for f,pts in zip(rows[:-1],loops):f['strap']=(pts,[Vector((0,0,1))]*len(pts))
    rows[-1]['strap']=rows[0]['strap']
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2;cam=base.hc.gk.ensure_camera('BR_R43_HipThrust')
    checks=[]
    selected=(0,17,37) if arm_proof else ((0,17,26,37,43,62) if probe else range(0,72,2))
    for i,f in enumerate(rows):
        if (probe or arm_proof) and i not in selected:continue
        r23.apply(stage,f,True);free.free_reins(gear,stage,base,f)
        shield=base.rr.carry_for('melee');bpy.context.view_layer.update()
        ids,points=source.source_hand_local(stage);assert ids==ref['ids']
        error=float(np.max(np.abs(points-np.array(ref['hand_local_coordinates']))));assert error<3e-6
        grip=(stage.sc.tt.matrix_world@f['spear']@Vector((0,0,ba.SPEAR_GRIP)))
        palm=stage.sc.rig.matrix_world@f['pose'].m['hand_r']@actor.sock_r.translation
        assert (grip-palm).length<3e-6
        horse_pairs=base.bm.crossings([stage.kit['spear']],base.bm.tree_of([stage.sc.horse_mesh]))
        body_pairs=ba.crossings_away([stage.kit['spear']],stage.sc.body,grip,.12)
        display_pairs=base.bm.crossings([stage.kit['spear']],base.bm.tree_of([base.warrior._STATE['display']]))
        assert horse_pairs==body_pairs==display_pairs==0,('lance contact',i,horse_pairs,body_pairs,display_pairs)
        row={'sample':i,'time_fraction':f['t'],'left_fist_error_m':error,'palm_grip_error_m':(grip-palm).length,
             'spear_horse_pairs':horse_pairs,'spear_source_body_outside_grip_pairs':body_pairs,
             'spear_outfit_pairs':display_pairs,'pose_solve':f['rep'],'grip_profile':f['grip_profile'],
             'arm_segment_lengths_m':f['arm_segment_lengths_m'],
             'seat':r28.seat_check(stage,f),'shield_contacts':base.rr.shield_crossings(shield)}
        checks.append(row)
        print('## R43 check',i,'horse',horse_pairs,'body',body_pairs,'outfit',display_pairs,'wrist',round(f['rep']['arm_r']['wrist_deg'],1),flush=True)
        if i not in selected:continue
        if arm_proof:
            for view,d in [('right',(1,0,-.08)),('right_front',(1,1,-.1))]:
                base.hc.gk.aim_camera(cam,Vector((-.22,-.30,1.78)),Vector(d),1.45)
                dest=OUT/'arm_proof'/view/f'{i:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                base.hc.gk.render_png(cam,dest,(640,640))
            continue
        for view,d,turn in [('side',(1,0,-.12),0),('front',(0,1,-.18),0),('game',base.hc.GAME_DIR,base.hc.facing_turn(1))]:
            stage.sc.tt.matrix_world=Matrix.Rotation(turn,4,'Z');bpy.context.view_layer.update()
            base.hc.gk.aim_camera(cam,Vector((0,0,1.45)),Vector(d),4.7)
            dest=OUT/'frames'/view/f'{i:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            base.hc.gk.render_png(cam,dest,(480,480))
        stage.sc.tt.matrix_world=Matrix.Identity(4);bpy.context.view_layer.update()
    r23.apply(stage,rest,True);free.free_reins(gear,stage,base,rest)
    for name,digest in protected.items():assert cloth.geometry_digest(bpy.data.objects[name])==digest,name
    for name,digest in materials.items():assert r14.r6.material_signature(bpy.data.materials[name])==digest,name
    for rel,digest in frozen.items():assert base.sha(base.REPO/rel)==digest,rel
    report={'source_sha256':frozen,'protected_meshes':protected,'material_signatures':materials,
            'checks':checks,'rein_checks':free.CHECKS,'constant_grip_choice':choice,'keys':KEYS,'samples':72,
            'cycle_ms':1800,'pose_sample_ms':25,'render_frame_ms':50,'rendered_samples':list(selected),
            'probe':probe or arm_proof,'author_review':'pending','installed':False,
            'right_palm_socket':list(map(list,actor.sock_r)),
            'author_correction':'Underhand! His arm is raised, lower it and bring it back for a thrust from the hip; prior palm-down clarification retained',
            'preservation':'R41 timing and all bones outside the right clavicle subtree unchanged. Grip trajectory lowered by 32 cm, drawn back to belt/hip; original palm center retained with a rigid 45-degree hand-local-X socket tilt. Original finger-local poses, arm lengths, meshes/materials retained.',
            'reference':'Adapted local complete mounted-body recipe, not mocap. Quaternius Standard inventory lacks spear/rider attacks. Primary visual reference: Fiore mounted low lance guards, Getty MS Ludwig XV 13 folio 41r, https://www.wiktenauer.com/wiki/Fiore_de%27i_Liberi/Mounted_Fencing . Guard reference only, not captured timing or claim of Byzantine specificity.',
            'scope':'Hip-level single palm-down thrust on separate candidate. Fixed saddle/horse and original meshes/materials/fists; complete body and connected right arm solved around original palm socket; shield follows protected left local hold. R40 reins retained.',
            'timing':'Chosen 1.8s review action with one strike. Not the native two-hit melee timeline; routing/retiming before game export remains pending.',
            'coverage':'73 pose solves and exact endpoint closure; sampled grip/finger/seat and actual spear/horse/body/outfit/forearm shield contacts; three Cycles cameras. Continuous collisions, all eight facings, entry from upright carry and complete anatomical hand quality not certified.'}
    (OUT/('arm_proof.json' if arm_proof else ('probe.json' if probe else 'manifest.json'))).write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R43 complete',flush=True)

if __name__=='__main__':main()
