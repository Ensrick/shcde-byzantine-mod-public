"""Current Border Rider standing shot, eight native facings; private 3D review."""
import sys,json,math,types
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import render_upright_selected_r34 as current
r28,base,source,r14,r23=current.r28,current.base,current.source,current.r14,current.r23
cloth,reins=current.cloth,current.reins
import build_actions as ba
OUT=base.ART/'border_rider/review/shoot_directions_r36'
def option(name,default):
    return next((float(v.split('=',1)[1]) for v in sys.argv if v.startswith('--'+name+'=')),default)


def actor_from_stage(stage,rest):
    a=ba.Actions.__new__(ba.Actions)
    for n in ('sc','rider','hr','torso_rest','back_z','s0','kit'):setattr(a,n,getattr(stage,n))
    a.quiver_rest=stage.kit['quiver'].matrix_world.copy()
    a.case_rest=stage.kit['case'].matrix_world.copy()
    a.pelvis_rest=rest['pose'].m['pelvis'].copy()
    a.head_rest=stage.pose0.m['Head'].copy()
    a.sock_l=rest['pose'].m['hand_l'].inverted()@rest['bow_m']
    a.sock_r=stage.sc.grip['r']['socket'].copy()
    a.digits_r={}
    a.ends=[Vector(v) for v in stage.kit['bow']['string_ends']]
    a.bow_pts=[v.co.copy() for v in stage.kit['bow'].data.vertices]
    a.bow_tris=[(p.vertices[0],p.vertices[i],p.vertices[i+1]) for p in stage.kit['bow'].data.polygons for i in range(1,len(p.vertices)-1)]
    # The round grip stays at the same palm center. During the lift the palm
    # pronates about that grip; preserve the original baked mitten geometry.
    a.rider.bow_in_hand=lambda roll:a.sock_l@Matrix.Rotation(math.radians(roll-300.),4,'Z')
    body=a.rider.body
    def original_fists(*args,**kwargs):
        kwargs['digits']={}
        return body(*args,**kwargs)
    a.rider.body=original_fists
    left,right=a.left_frame,a.right_frame
    def current_hold(pose,S,spec,prm,absorb):
        if spec[0]=='hold':return pose.m['spine_03']@rest['pose'].m['spine_03'].inverted()@rest['bow_m']
        return left(pose,S,spec,prm,absorb)
    def current_right(pose,S,spec,prm,bow,draw):
        if spec[0]=='thigh':return pose.m['pelvis']@rest['pose'].m['pelvis'].inverted()@rest['pose'].m['hand_r']
        target=right(pose,S,spec,prm,bow,draw)
        if spec[0] in ('string','release'):
            target=Matrix.Translation(bow.to_3x3().col[2].normalized()*.035)@target
        return target
    a.left_frame=current_hold;a.right_frame=current_right
    nock_bow=a.nock_bow
    def lifted_nock(pose,S,cant,lean=0.):
        return Matrix.Translation(Vector((0,0,option('nock-up',.12))))@nock_bow(pose,S,cant,lean)
    a.nock_bow=lifted_nock
    full_bow=a.full_bow
    def arrow_rest_bow(pose,S,cant,lean=0.):
        bow,draw=full_bow(pose,S,cant,lean)
        bow.translation-=bow.to_3x3().col[2].normalized()*.035
        return bow,draw
    a.full_bow=arrow_rest_bow
    def phase_body(phase,S,absorb=0.):
        k0,k1,w=ba.bracket(ba.SHOT_KEYS,phase);x,y=ba.SHOT_KEYS[k0],ba.SHOT_KEYS[k1]
        return a.rider.body(S,lean=x['lean']+(y['lean']-x['lean'])*w,
            twist=(x['twist']+(y['twist']-x['twist'])*w)*option('twist',1.35),
            look=(x['look'][0]+(y['look'][0]-x['look'][0])*w,x['look'][1]+(y['look'][1]-x['look'][1])*w),absorb=absorb)
    a.phase_body=phase_body
    return a


def build(stage,rest):
    actor=actor_from_stage(stage,rest)
    raw=json.loads((base.br.DATA/'actions.json').read_text(encoding='utf-8'))['states']['shot']['keys']
    keys={int(k):{n:v for n,v in row.items() if not n.startswith('_')} for k,row in raw.items()}
    for row in keys.values():
        row['cant']=option('cant',-20.);row['nock_cant']=option('nock-cant',60.)
    for phase,roll,sw in ((9,180,-90),(12,195,-60),(16,215,-30),(20,225,-15),
                          (21,225,-15),(22,225,-15),(24,215,-30),(28,180,-90)):
        keys[phase]['roll_b']=roll;keys[phase]['swivel_l']=sw
    rows=[];prev=None;horse=base.bm.tree_of([stage.sc.horse_mesh])
    for phase in range(1,33):
        pose,rep,draw,roll,sel=actor.shot_pose_local(phase,rest['S'],0.,keys,prev,horse)
        prev=sel
        if phase<=6 or phase==32:
            basis=pose.basis();rb=rest['pose'].basis()
            for n in pose.subtree('clavicle_l'):basis[n]=rb[n].copy()
            pose=base.br.Pose(stage.sc.rig).fk(basis)
        rows.append({**rest,'pose':pose,'p':phase,'rep':rep,'draw_len':draw,'roll_b':roll,'sel':sel,'reins':[]})
    actor.solve_right(rows)
    # Blend the connected chain across the short lift rather than retargeting
    # the fist independently at the two in-between frames.
    lift_a=rows[5]['pose'].basis();lift_b=rows[8]['pose'].basis()
    for f in rows[6:8]:
        basis=f['pose'].basis();mix=r28.r26.rigid_blend_basis(lift_a,lift_b,ba.smooth((f['p']-6)/3))
        for n in f['pose'].subtree('clavicle_l'):basis[n]=mix[n]
        f['pose']=base.br.Pose(stage.sc.rig).fk(basis)
    # Return the complete bow-arm chain smoothly to the accepted local hold.
    # Do not snap only the wrist or move detached joints at the loop boundary.
    end_basis=rest['pose'].basis();start_basis=rows[27]['pose'].basis()
    for f in rows[28:]:
        basis=f['pose'].basis()
        mix=r28.r26.rigid_blend_basis(start_basis,end_basis,ba.smooth((f['p']-28)/4))
        for n in f['pose'].subtree('clavicle_l'):basis[n]=mix[n]
        f['pose']=base.br.Pose(stage.sc.rig).fk(basis)
    for f in rows:
        p=f['pose'];phase=f['p']
        for side in ('l','r'):
            for n in source.digits(p,side):assert np.allclose(np.array(p.basis([n])[n]),np.eye(4),atol=4e-6),n
        f['bow_m']=p.m['hand_l']@actor.rider.bow_in_hand(f['roll_b'])
        f['spear']=p.m['spine_03']@rest['pose'].m['spine_03'].inverted()@rest['spear']
        f['strap']=base.br.strap_path(p,stage.kit['anchors'],f['spear'])
        sock=p.m['hand_r']@actor.sock_r;d=f['bow_m'].to_3x3().col[1].normalized()
        if phase in ba.ARROW_ON_STRING:
            f['nock']=sock.translation;f['arrow']=ba.br_frame(sock.translation,d)
        else:
            f['nock']=f['bow_m']@Vector((0,-.139,0))
            if phase in ba.ARROW_IN_HAND:
                down=-actor.quiver(p).to_3x3().col[2].normalized()
                aim=d if phase>=7 else down
                f['arrow']=ba.br_frame(sock.translation,aim)
            else:f['arrow']=None
    return actor,rows


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'probe').mkdir(exist_ok=True)
    frozen=json.loads((HERE/'upright_selected_r34_receipt.json').read_text())['source_sha256']
    for p in (Path(__file__),Path(ba.__file__),base.br.DATA/'actions.json'):frozen[str(p.relative_to(base.REPO))]=base.sha(p)
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    ref=source.reference_snapshot();stage,originals,_=r14.prepare();source.validate_reference(stage,ref)
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    idle,_,_=r28.build(stage,originals,socket,.50)
    idle=[r28.gesture(stage,r28.synchronize_seat(stage,f)) for f in idle]
    r28.r26.install_horse_samples(stage,idle);rest=idle[0];r23.apply(stage,rest,True)
    dye=cloth.install(stage,base);cloth.tint(dye,base,base.cs.RED)
    protected={o.name:cloth.geometry_digest(o) for o in bpy.data.objects if o.type=='MESH'}
    materials={m.name:r14.r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    stage.sc.horse_rest();bpy.context.view_layer.update();gear=reins.rear.build(stage,base);reins.rear.r30.tint(gear,base,base.cs.RED)
    r23.apply(stage,rest,True)
    if '--search-clear' in sys.argv:
        actor=actor_from_stage(stage,rest);p,_=actor.phase_body(21,rest['S'])
        test=base.br.mesh_object('BR_R36_Clearance_Probe',bmesh.new(),base.br.material('br_string','string'),parent=stage.sc.tt)
        candidates=[]
        for cant in (-60,-40,-20,0,20,40,60,80):
            bow,draw=actor.full_bow(p,rest['S'],cant)
            ranked=[]
            for roll in range(0,360,15):
                sock=actor.sock_l@Matrix.Rotation(math.radians(roll),4,'Z')
                for sw in range(-180,180,15):
                    pc=p.clone();rr=actor.rider._arm(pc,'l',bow@sock.inverted(),rest['S'].to_3x3(),sw)
                    ranked.append((rr['wrist_deg']+60*(rr['short_mm']>1),roll,sw,rr,pc))
            for cost,roll,sw,rr,pc in sorted(ranked,key=lambda x:x[0])[:6]:
                f={**rest,'pose':pc,'bow_m':bow}
                r23.apply(stage,f,True)
                base.br.replace_mesh(test,base.warrior.string_path_mesh(bow,actor.anchor(pc)))
                bpy.context.view_layer.update()
                hits=base.bm.crossings([test],base.bm.tree_of([base.warrior._STATE['display'],stage.sc.horse_mesh]))
                arm=r14.r9.r8.r7.contacts(r14.r9.r8.r7.selection())['forearm_body_pairs']
                candidates.append((hits+arm,cost,cant,roll,sw,rr))
        print('## clearance search',sorted(candidates)[:16],flush=True)
        return
    if '--search-grip' in sys.argv:
        actor=actor_from_stage(stage,rest)
        for phase in (9,21):
            p,_=actor.phase_body(phase,rest['S'])
            bow=actor.nock_bow(p,rest['S'],60) if phase==9 else actor.full_bow(p,rest['S'],option('cant',25))[0]
            results=[]
            for roll in range(0,360,15):
                sock=actor.sock_l@Matrix.Rotation(math.radians(roll),4,'Z')
                for sw in range(-180,180,15):
                    pc=p.clone();rr=actor.rider._arm(pc,'l',bow@sock.inverted(),rest['S'].to_3x3(),sw)
                    results.append((rr['wrist_deg']+60*(rr['short_mm']>1),roll,sw,rr))
            print('## grip search',phase,sorted(results)[:12],flush=True)
        return
    actor,frames=build(stage,rest)
    arrow=base.br.build_arrow();arrow.name='BR_R36_Shooting_Arrow';arrow.parent=stage.sc.tt
    string=base.br.mesh_object('BR_R36_Drawn_String',bmesh.new(),base.br.material('br_string','string'),parent=stage.sc.tt)
    checks=[]
    base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('BR_R36_Eight_Shooting_Directions')
    probe='--probe' in sys.argv
    diagnose='--diagnose' in sys.argv
    check_all='--check-all' in sys.argv
    phases=range(1,33) if check_all else ((1,9,21) if diagnose else ((1,6,7,9,16,21,22,28,30,32) if probe else range(1,33)))
    for f in frames:
        if f['p'] not in phases:continue
        r23.apply(stage,f,True)
        # Reins hang at the original saddle-side anchor; the draw hand is free.
        joins,paths=reins.apply(gear,stage,base,{**f,'pose':rest['pose']})
        stage.kit['bow_string'].hide_render=True
        base.br.replace_mesh(string,base.warrior.string_path_mesh(f['bow_m'],f['nock']))
        arrow.hide_render=f['arrow'] is None
        if f['arrow'] is not None:arrow.matrix_basis=f['arrow']
        bpy.context.view_layer.update()
        ids,points=source.source_hand_local(stage);assert ids==ref['ids']
        error=float(np.max(np.abs(points-np.array(ref['hand_local_coordinates']))));assert error<3e-6
        contact=r14.contacts(stage)
        actual_string=base.bm.crossings([string],base.bm.tree_of([base.warrior._STATE['display'],stage.sc.horse_mesh]))
        drawn_contacts={name:base.bm.crossings([string],base.bm.tree_of(obs)) for name,obs in {
            'hands':[bpy.data.objects[base.warrior.ARMS]],'tack':[stage.kit['tack']],
            'quiver':[stage.kit['quiver']],'spear':[stage.kit['spear']]}.items()}
        arm=r14.r9.r8.r7.contacts(r14.r9.r8.r7.selection())
        arrow_body=base.bm.crossings([arrow],base.bm.tree_of([base.warrior._STATE['display'],stage.sc.horse_mesh])) if not arrow.hide_render else 0
        checks.append({'phase':f['p'],'source_fist_error_m':error,'contacts':contact,
                       'drawn_string_body_horse_pairs':actual_string,'arrow_body_horse_pairs':arrow_body,
                       'drawn_string_other_pairs':drawn_contacts,
                       'arm_body':arm,'seat':r28.seat_check(stage,f),'reins':reins.checks(gear,stage,base,paths),
                       'solver_report':f['rep'],'arrow_visible':not arrow.hide_render})
        print('## R36 phase',f['p'],'fist',error,'string hits',actual_string,'arrow hits',arrow_body,'forearm',arm['forearm_body_pairs'],flush=True)
        if diagnose and not check_all:
            from mathutils.bvhtree import BVHTree
            for label,obj in [('string',string),('arrow',arrow)]:
                if obj.hide_render:continue
                co,tr=base.hc.ac.world_mesh(obj)
                pt=BVHTree.FromPolygons(co.tolist(),tr.tolist(),all_triangles=True)
                for target in (base.warrior._STATE['display'],stage.sc.horse_mesh):
                    bc,bt=base.hc.ac.world_mesh(target)
                    tree=BVHTree.FromPolygons(bc.tolist(),bt.tolist(),all_triangles=True)
                    hits=pt.overlap(tree)
                    ev=target.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
                    me.calc_loop_triangles();roles={};sides={}
                    for aa,bb in hits:
                        mi=me.polygons[me.loop_triangles[bb].polygon_index].material_index
                        role=target.data.materials[mi].name if mi<len(target.data.materials) else str(mi)
                        roles[role]=roles.get(role,0)+1
                        center=Vector(bc[bt[bb]].mean(axis=0))
                        if 'Bracer' in role:
                            side=min(('l','r'),key=lambda s:(center-f['pose'].head('lowerarm_'+s)).length+(center-f['pose'].head('hand_'+s)).length)
                            sides[side]=sides.get(side,0)+1
                    ev.to_mesh_clear()
                    print('## diagnostic',f['p'],label,target.name,'hits',len(hits),
                          'roles',roles,'bracer_sides',sides,'locations',[list(co[tr[a]].mean(axis=0)) for a,b in hits[:4]],flush=True)
            print('## draw frames',f['p'],'bow',list(f['bow_m'].translation),'nock',list(f['nock']),
                  'anchor',list(actor.anchor(f['pose'])),'head',list(f['pose'].head('Head')),flush=True)
            continue
        if check_all:continue
        if probe:
            for view,d in [('front',(0,1,-.12)),('side',(-1,0,-.12)),('threequarter',(-1,1,-.18))]:
                base.hc.gk.aim_camera(cam,Vector((0,-.35,1.85)),Vector(d),1.90)
                base.hc.gk.render_png(cam,OUT/'probe'/f'p{f["p"]:02d}_{view}.png',(512,512))
        else:
            for facing in range(8):
                stage.sc.tt.rotation_euler.z=base.hc.facing_turn(facing);bpy.context.view_layer.update()
                base.hc.gk.aim_camera(cam,Vector((0,0,1.60)),Vector(base.hc.GAME_DIR),4.10)
                path=OUT/'frames'/f'f{facing}'/f'{f["p"]:02d}.png';path.parent.mkdir(parents=True,exist_ok=True)
                base.hc.gk.render_png(cam,path,(432,432))
            stage.sc.tt.rotation_euler.z=0;bpy.context.view_layer.update()
    arrow.hide_render=string.hide_render=True
    stage.kit['bow_string'].hide_render=False;r23.apply(stage,rest,True)
    for name,sha in protected.items():assert cloth.geometry_digest(bpy.data.objects[name])==sha,name
    for name,sha in materials.items():assert r14.r6.material_signature(bpy.data.materials[name])==sha,name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    report={'operation':'Current kit/hand/hold/quiver adaptation of existing standing shot; eight aligned native facings.',
            'source_sha256':frozen,'protected_meshes':protected,'material_signatures':materials,'checks':checks,'shot_table':ba.SHOT_TABLE,
            'entry_ms':50,'release_phase':22,'author_review':'pending','installed':False,'probe':probe,'check_only':check_all,
            'candidate_parameters':{'cant_deg':option('cant',-20),'nock_cant_deg':option('nock-cant',60),
                                    'nock_lift_m':option('nock-up',.12),'torso_twist_factor':option('twist',1.35),
                                    'arrow_rest_above_grip_m':.035},
            'coverage':'Static standing horse reference, original digit local poses, current bow palm center; keyed draft adapted to current quiver. Eight aligned horse/aim facings; independent relative facings and moving/asynchronous horse not certified. Numeric contacts are diagnostics; failures recorded explicitly. contacts.bow_string_* fields refer to the HIDDEN legacy brace string, not the visible drawn string. Original left fist core checked; right digit transforms checked but right source mesh core not separately certified.'}
    (OUT/('probe.json' if probe else 'manifest.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R36 complete',len(checks),'phases',flush=True)


if __name__=='__main__':main()
