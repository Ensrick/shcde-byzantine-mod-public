"""R8 isolated wrist review: align the actual metacarpal ray, not mirrored channels."""
import sys,json,math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector,Quaternion
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import left_elbow_r7 as r7
r6=r7.r6;base=r7.base
OUT=base.ART/'border_rider'/'review'/'wrist_r8'

def directions(p):
    fore=(p.head('hand_l')-p.head('lowerarm_l')).normalized()
    # Proximal middle-finger joint is at the knuckle, not its curled fingertip.
    hand=(p.head('middle_01_l')-p.head('hand_l')).normalized()
    return fore,hand

def correct(original):
    p=original.clone();fore,hand=directions(p)
    angle=hand.angle(fore)
    p.rotate('hand_l',hand.rotation_difference(fore))
    fa,ha=directions(p)
    assert fa.angle(ha)<1e-4
    before,after=original.basis(),p.basis()
    digits=[n for n in p.subtree('hand_l') if n!='hand_l']
    for n in p.order:
        if n not in p.subtree('hand_l'):
            assert np.allclose(np.array(original.m[n]),np.array(p.m[n]),atol=2e-6),n
    for n in digits:assert np.allclose(np.array(before[n]),np.array(after[n]),atol=2e-5),n
    assert (p.head('hand_l')-original.head('hand_l')).length<1e-6
    assert np.allclose(np.linalg.svd(np.array(original.m['hand_l'])[:3,:3],compute_uv=False),
                       np.linalg.svd(np.array(p.m['hand_l'])[:3,:3],compute_uv=False),atol=2e-5)
    return p,{'before_metacarpal_forearm_deg':math.degrees(angle),
              'after_metacarpal_forearm_deg':math.degrees(fa.angle(ha)),
              'preserved_finger_local_matrices':len(digits),
              'forearm_direction':list(fa),'metacarpal_direction':list(ha)}

def visible_hand_selection(stage,p):
    """Identify nonempty left skin on the current evaluated MASK result."""
    obj=bpy.data.objects[base.warrior.ARMS]
    groups={g.index:g.name for g in obj.vertex_groups}
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    try:
        points=[]
        for v in mesh.vertices:
            weight=sum(g.weight for g in v.groups if groups[g.group].endswith('_l') and
                       groups[g.group].startswith(('hand_','index_','middle_','ring_','pinky_','thumb_')))
            if weight>=base.warrior.HAND_SHOW:points.append(evaluated.matrix_world@v.co)
        assert len(points)>20,'Missing actual visible left-hand selection'
        wrist=stage.sc.rig.matrix_world@p.head('hand_l')
        knuckle=stage.sc.rig.matrix_world@p.head('middle_01_l')
        return {'object':obj.name,'evaluated_left_hand_vertices':len(points),
                'wrist_world_m':list(wrist),'middle_knuckle_world_m':list(knuckle),
                'nearest_vertex_to_knuckle_mm':min((v-knuckle).length for v in points)*1000}
    finally:evaluated.to_mesh_clear()

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'proof'
    OUT.mkdir(parents=True,exist_ok=True)
    frozen=json.loads((r7.OUT/'loop_manifest.json').read_text())['source_sha256']
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    stage,frames,_=r6.prepare();r6.padded_materials();sel=r7.selection()
    materials={m.name:r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    base.rs.setup_render(base.CFG,12 if mode=='loop' else 24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
    bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('WristR8_Review')
    views={'front':(0,1,-.18),'left':(-1,0,-.15),'front_left':(-1,1,-.2),'back_left':(-1,-1,-.18)}
    checks=[];new=[];old=[]
    for f in frames:
        p6,_=r6.move_arm(stage,f['pose'])
        f6={**f,'pose':p6};p7,_=r7.correct(stage,p6)
        f7=r7.equipped_frame(stage,f6,p7);old.append(f7)
        p8,rep=correct(p7);f8=r7.equipped_frame(stage,f7,p8);new.append(f8)
        r6.apply(stage,f8)
        rep.update(phase=f['p'],contacts=r7.contacts(sel),hand_landmarks=visible_hand_selection(stage,p8))
        for name,objs in [('horse',[stage.sc.horse_mesh]),('outfit',[base.warrior._STATE['display']]),('spear',[stage.kit['spear']])]:
            tree=base.bm.tree_of(objs)
            rep['bow_'+name+'_pairs']=base.bm.crossings([stage.bow],tree)
            rep['string_'+name+'_pairs']=base.bm.crossings([stage.kit['bow_string']],tree)
        checks.append(rep)
        if mode=='loop':
            for view in ('front_left','left'):
                dest=OUT/'loop'/view/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                base.hc.gk.aim_camera(cam,Vector((.05,-.1,1.78)),Vector(views[view]),1.32)
                base.hc.gk.render_png(cam,dest,(384,384))
            print('## R8 loop phase',f['p'],flush=True)
    if mode=='proof':
        for prefix,f in [('before',old[0]),('after',new[0])]:
            r6.apply(stage,f)
            for view,d in views.items():
                base.hc.gk.aim_camera(cam,Vector((.05,-.1,1.78)),Vector(d),1.32)
                base.hc.gk.render_png(cam,OUT/f'{prefix}_{view}.png',(640,640))
                print('## R8 rendered',prefix,view,flush=True)
            centre=stage.sc.rig.matrix_world @ ((f['pose'].head('hand_l')+f['pose'].head('middle_01_l'))*.5)
            for view in ('front','left','back_left'):
                base.hc.gk.aim_camera(cam,centre,Vector(views[view]),.62)
                base.hc.gk.render_png(cam,OUT/f'{prefix}_wrist_{view}.png',(640,640))
    for m in base.warrior._STATE['source'].data.materials:assert r6.material_signature(m)==materials[m.name],m.name
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    (OUT/f'{mode}_manifest.json').write_text(json.dumps({'checks':checks,'material_signatures':materials,
        'idle_table':base.bid.IDLE_TABLE,'entry_duration_ms':150,'recipe_sha256':base.sha(Path(__file__)),
        'source_sha256':frozen,
        'method':'Minimal whole-hand rotation aligns wrist-to-middle-knuckle ray with elbow-to-wrist ray; hand and bow move together.',
        'author_review':'pending','installed':False},indent=2))
    print('## R8 maxima', {k:max(c[k] for c in checks) for k in checks[0] if k.endswith('_pairs') or k.endswith('_deg')},flush=True)

if __name__=='__main__':main()
