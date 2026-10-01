"""R7: left elbow clearance over approved R6; palm-to-bow grip fixed."""
import json,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import idle_padded_r6 as r6
base=r6.base
OUT=base.ART/'border_rider'/'review'/'left_elbow_r7'

def correct(stage, original, outward=.09, forward=.10, guide=(.12,-.03,-.26), straighten=True,hand_outward=.10,forearm_roll_deg=-40):
    p=original.clone();hand=p.m['hand_l'].copy()
    root=p.head('upperarm_l');old_elbow=p.head('lowerarm_l')
    actor=stage.sc.tt.matrix_world.to_3x3()
    hand.translation+=actor@Vector((hand_outward,0,0))
    # Shift the grip slightly to the rider's left. The corrected outward elbow
    # also requires hand and bow to turn together, avoiding an ~80deg wrist bend.
    axis=(hand.translation-root).normalized()
    pole=(old_elbow-root+actor@Vector((outward,-forward,0)) if guide is None else actor@Vector(guide))
    pole-=axis*pole.dot(axis)
    assert pole.length>.001
    short,bend=base.br.hinge_limb(p,'upperarm_l','lowerarm_l',hand.translation,
                                pole,stage.sc.signs['upperarm_l'])
    if forearm_roll_deg:
        p.rotate('lowerarm_l',Quaternion(p.axis('lowerarm_l',1),forearm_roll_deg*np.pi/180))
    hand_rot=hand.to_3x3().to_4x4()
    if straighten:
        reference=p.m['lowerarm_l']@p.rel['hand_l']
        hand_rot=(reference.to_quaternion()@stage.sc.grip['l']['straight']).to_matrix().to_4x4()
    p.set('hand_l',Matrix.Translation(p.head('hand_l'))@hand_rot)
    before,after=original.basis(),p.basis()
    fingers=[n for n in p.subtree('hand_l') if n!='hand_l'];assert fingers
    allowed=set(p.subtree('upperarm_l'))
    for n in p.order:
        if n not in allowed:assert np.allclose(np.array(original.m[n]),np.array(p.m[n]),atol=2e-6),n
    for n in fingers:assert np.allclose(np.array(before[n]),np.array(after[n]),atol=2e-5),n
    for n in ('upperarm_l','lowerarm_l','hand_l'):
        assert np.allclose(np.linalg.svd(np.array(original.m[n])[:3,:3],compute_uv=False),
                           np.linalg.svd(np.array(p.m[n])[:3,:3],compute_uv=False),atol=2e-5),n
    error=(p.head('hand_l')-hand.translation).length*1000
    assert error<.01
    if not straighten:assert hand.to_quaternion().rotation_difference(p.m['hand_l'].to_quaternion()).angle<1e-5
    return p,{'elbow_bias_outward_m':outward,'elbow_bias_forward_m':forward,
              'hand_outward_m':hand_outward,'forearm_roll_deg':forearm_roll_deg,
              'guide':guide,'shoulder':list(root),'old_elbow':list(old_elbow),
              'new_elbow':list(p.head('lowerarm_l')),'wrist':list(hand.translation),
              'actual_elbow_shift_m':list(p.head('lowerarm_l')-old_elbow),
              'unreachable_mm':short*1000,'elbow_bend_deg':bend,
              'wrist_diagnostic_deg':base.br.wrist_bend(p,'l',stage.sc.grip['l']['straight']),
              'fixed_wrist_target_error_mm':error,'preserved_finger_local_matrices':len(fingers),
              'hand_turn_deg':float(hand.to_quaternion().rotation_difference(p.m['hand_l'].to_quaternion()).angle*180/np.pi)}

def equipped_frame(stage,f,p):
    assert np.allclose(np.array(stage.sc.rig.matrix_world),np.array(stage.sc.tt.matrix_world),atol=1e-6)
    delta=p.m['hand_l']@f['pose'].m['hand_l'].inverted()
    bow=delta@f['bow_m']
    # Palm-to-bow transform remains exactly the old grip transform.
    assert np.allclose(np.array(p.m['hand_l'].inverted()@bow),
                       np.array(f['pose'].m['hand_l'].inverted()@f['bow_m']),atol=2e-5)
    return {**f,'pose':p,'bow_m':bow}

def selection():
    obj=base.warrior._STATE['source'];me=obj.data
    lw=np.zeros(len(me.vertices));aw=lw.copy();groups={g.index:g.name for g in obj.vertex_groups}
    for v in me.vertices:
        for g in v.groups:
            n=groups[g.group]
            if n.startswith(('upperarm_','lowerarm_','hand_','index_','middle_','ring_','pinky_','thumb_')):
                aw[v.index]+=g.weight
                if n.endswith('_l'):lw[v.index]+=g.weight
    assert np.count_nonzero(lw>.55)>0
    return lw,aw

def contacts(sel):
    lw,aw=sel
    obj=base.warrior._STATE['display'];me=obj.data
    co,tr=base.hc.ac.world_mesh(obj)
    # Posed quads can choose a different diagonal from the bind mesh. Derive
    # triangle regions from the current draped mesh, never bind triangulation.
    me.calc_loop_triangles()
    assert np.array_equal(tr,np.array([list(t.vertices) for t in me.loop_triangles]))
    roles=np.array([me.materials[me.polygons[t.polygon_index].material_index].name.split('.')[0]
                    for t in me.loop_triangles])
    assert len(co)==len(lw)
    arm=np.min(lw[tr],axis=1)>.55;body=np.max(aw[tr],axis=1)<.1
    forearm=arm&(roles=='Warrior_Bracer')
    assert arm.sum() and body.sum() and forearm.sum()
    ai,bi=np.where(arm)[0],np.where(body)[0]
    bt=BVHTree.FromPolygons(co.tolist(),tr[body].tolist(),all_triangles=True)
    at=BVHTree.FromPolygons(co.tolist(),tr[arm].tolist(),all_triangles=True)
    ft=BVHTree.FromPolygons(co.tolist(),tr[forearm].tolist(),all_triangles=True)
    count={}
    for a,b in at.overlap(bt):
        key=roles[ai[a]]+' / '+roles[bi[b]];count[key]=count.get(key,0)+1
    return {'selected_arm_triangles':len(ai),'selected_forearm_triangles':int(forearm.sum()),
            'selected_body_triangles':len(bi),'arm_body_pairs':sum(count.values()),
            'forearm_body_pairs':len(ft.overlap(bt)),'pairs_by_role':count}

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'review'
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((r6.OUT/'manifest.json').read_text())['source_sha256']
    for path in (Path(r6.__file__),Path(__file__),Path(r6.fit.__file__),Path(r6.maps.__file__),
                 Path(base.rs.__file__),Path(base.hc.__file__),Path(base.hc.ac.__file__),Path(base.hc.gk.__file__)):
        frozen[str(path.relative_to(base.REPO))]=base.sha(path)
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    stage,frames,_=r6.prepare();r6.padded_materials();sel=selection()
    materials={m.name:r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    r6poses=[]
    for f in frames:
        p,_=r6.move_arm(stage,f['pose']);r6poses.append({**f,'pose':p})
    if mode=='probe':
        f=r6poses[0];result=[]
        for hand_out,roll in ((.10,-40),(.10,-20),(.10,20),(.10,40),(.14,-20),(.14,20),(.18,0)):
            p,rep=correct(stage,f['pose'],hand_outward=hand_out,forearm_roll_deg=roll)
            r6.apply(stage,equipped_frame(stage,f,p))
            row={**rep,**contacts(sel)}
            row['bow_horse_pairs']=base.bm.crossings([stage.bow],base.bm.tree_of([stage.sc.horse_mesh]))
            row['bow_outfit_pairs']=base.bm.crossings([stage.bow],base.bm.tree_of([base.warrior._STATE['display']]))
            result.append(row)
            print('## R7 probe hand outward/roll',hand_out,roll,'arm',row['arm_body_pairs'],'forearm',row['forearm_body_pairs'],
                  'bow horse/outfit',row['bow_horse_pairs'],row['bow_outfit_pairs'],flush=True)
        (OUT/'probe.json').write_text(json.dumps(result,indent=2));return
    base.rs.setup_render(base.CFG,12 if mode=='loop' else 24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('LeftElbowR7_Review')
    views={'front':(0,1,-.18),'left':(-1,0,-.15),
           'front_left':(-1,1,-.2),'back_left':(-1,-1,-.18)}
    def render(f,prefix):
        r6.apply(stage,f)
        for view,d in views.items():
            base.hc.gk.aim_camera(cam,Vector((.05,-.1,1.78)),Vector(d),1.32)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_{view}.png',(640,640))
            print('## R7 rendered',prefix,view,flush=True)
    if mode=='review':render(r6poses[0],'before')
    checks=[];corrected=[]
    for f in r6poses:
        r6.apply(stage,f);before=contacts(sel)
        p,rep=correct(stage,f['pose']);nf=equipped_frame(stage,f,p);corrected.append(nf)
        r6.apply(stage,nf);rep.update(phase=f['p'],before=before,after=contacts(sel))
        rep['bow_horse_pairs']=base.bm.crossings([stage.bow],base.bm.tree_of([stage.sc.horse_mesh]))
        rep['bow_outfit_pairs']=base.bm.crossings([stage.bow],base.bm.tree_of([base.warrior._STATE['display']]))
        rep['bow_slung_spear_pairs']=base.bm.crossings([stage.bow],base.bm.tree_of([stage.kit['spear']]))
        string=stage.kit.get('bow_string')
        rep['bow_string_tested']=bool(string)
        if string:
            rep['bow_string_outfit_pairs']=base.bm.crossings([string],base.bm.tree_of([base.warrior._STATE['display']]))
            rep['bow_string_horse_pairs']=base.bm.crossings([string],base.bm.tree_of([stage.sc.horse_mesh]))
        checks.append(rep)
        if mode=='loop':
            for view in ('front_left','left'):
                dest=OUT/'loop'/view/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                base.hc.gk.aim_camera(cam,Vector((.05,-.1,1.78)),Vector(views[view]),1.32)
                base.hc.gk.render_png(cam,dest,(384,384))
            print('## R7 loop phase',f['p'],flush=True)
    if mode in ('review','review_after'):
        render(corrected[0],'after')
        r6.apply(stage,corrected[0])
        base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((-1,1,-.35)),3.9)
        base.hc.gk.render_png(cam,OUT/'whole_rider.png',(640,640))
    for mat in base.warrior._STATE['source'].data.materials:assert r6.material_signature(mat)==materials[mat.name],mat.name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    report={'change':'Left elbow moved outside torso using outward/downward guide; grip shifted 100mm left; forearm pronation -40deg; hand and bow moved together to retain grip and straighten wrist. R6 right arm and materials preserved.',
            'mode':mode,'checks':checks,'source_sha256':frozen,'material_signatures':materials,
            'coverage':'32 sampled poses; left arm chain, calibrated straight wrist and unchanged palm-to-bow grip; 20 finger-local matrices, arm bone scale, non-left-arm bones and all materials preserved; selected arm/body and bow/equipment triangle checks.',
            'idle_table':base.bid.IDLE_TABLE,'entry_duration_ms':150,
            'limitations':['Blended shoulder seams and garment-layer contacts remain outside a complete clearance guarantee.',
                           'Limited wrist diagnostic is not full anatomical validation.',
                           'Shield hidden for arm diagnostic; forearm shield fitting and other actions remain pending.'],
            'author_review':'pending','installed':False}
    (OUT/f'{mode}_manifest.json').write_text(json.dumps(report,indent=2))
    print('## R7 max forearm before/after',max(c['before']['forearm_body_pairs'] for c in checks),
          max(c['after']['forearm_body_pairs'] for c in checks),flush=True)

if __name__=='__main__':main()
