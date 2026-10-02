"""R40 attachment-only correction: reins rest at saddle, never in weapon hand."""
import sys,json,math
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import melee_lance_r39 as prior
base,reins=prior.base,prior.reins
OUT=base.ART/'border_rider/review/melee_free_reins_r40'
CHECKS=[]

def shield_surface(obj):
    # BMesh UV-sphere face/loop numbering can differ across fresh processes.
    # Compare actual local surface and material membership, not index order.
    coords=[tuple(round(float(x),8) for x in v.co) for v in obj.data.vertices]
    faces=[]
    for p in obj.data.polygons:
        loop=[coords[i] for i in p.vertices]
        canonical=min(tuple(loop[k:]+loop[:k]) for k in range(len(loop)))
        faces.append((p.material_index,canonical))
    return sorted(coords),sorted(faces)

def free_reins(state,stage,base,f):
    # Preserve the accepted rear-to-saddle connections. Its temporary old
    # rein mesh is immediately replaced; the final geometry has no palm target.
    joins=reins.rear.apply(state,stage,base,f)
    tree=base.bm.tree_of([stage.sc.horse_mesh])
    tt=stage.sc.tt.matrix_world;inv=tt.inverted()
    torso=stage.sc.horse.matrix_world@stage.sc.horse.pose.bones['Torso2'].matrix
    if 'r40_saddle_ends' not in state:
        co,_=base.hc.ac.world_mesh(stage.kit['tack'])
        # Named horse-fixed drape anchors above the saddle's front. Obtain them
        # from actual saddle bounds, then bind to horse torso, not either hand.
        y=float(co[:,1].min())+.15;z=float(co[:,2].max())+.055
        state['r40_saddle_ends']={s:torso.inverted()@Vector((s*.065,y,z)) for s in (-1,1)}
    bm=bmesh.new();paths=[]
    for side in (-1,1):
        bit=tt@(f['hp']['Head']@state['bit_head_local'][side])
        end=torso@state['r40_saddle_ends'][side]
        world_side=1 if bit.x>0 else -1
        points,normals=reins.safe_path(tree,bit,end,world_side)
        base.br.add_band(bm,[inv@p for p in points],[(inv.to_3x3()@n).normalized() for n in normals],reins.WIDTH,reins.THICK)
        paths.append(points)
    # Join the loose reins across the saddle so they remain a draped loop.
    a,b=paths[0][-1],paths[1][-1]
    bridge=[a.lerp(b,k/16)+Vector((0,0,.018*math.sin(math.pi*k/16))) for k in range(17)]
    base.br.add_band(bm,[inv@p for p in bridge],[Vector((0,0,1))]*len(bridge),reins.WIDTH,reins.THICK)
    base.br.replace_mesh(state['reins'],bm);state['reins'].hide_render=False
    bpy.context.view_layer.update()
    horse_pairs=base.bm.crossings([state['reins']],tree)
    assert horse_pairs==0,('reins/horse',f['p'],horse_pairs)
    hands={s:stage.sc.rig.matrix_world@f['pose'].m['hand_'+s]@stage.sc.grip[s]['socket'].translation for s in ('l','r')}
    distances={s:min((p-h).length for line in paths+[bridge] for p in line) for s,h in hands.items()}
    assert min(distances.values())>.08,('rein too near palm',f['p'],distances)
    CHECKS.append({'phase':f['p'],'full_horse_rein_triangle_pairs':horse_pairs,
                   'minimum_centerline_to_palm_m':distances,'endpoints_world':[list(a),list(b)],
                   'saddle_bound_anchor_local':{str(s):list(v) for s,v in state['r40_saddle_ends'].items()}})
    return joins,paths

def main():
    # Reuse R39 unchanged; only substitute the rein attachment implementation.
    prior.OUT=OUT;reins.apply=free_reins
    prior.main()
    path=OUT/('probe.json' if '--probe' in sys.argv else 'manifest.json')
    report=json.loads(path.read_text())
    old=json.loads((base.ART/'border_rider/review/melee_lance_r39/manifest.json').read_text())
    exceptions={'BR_Chi_Rho_Shield_Arm','BR_Chi_Rho_Shield_Saddle','BR_Felt_Cap'}
    for name,digest in report['protected_meshes'].items():
        if name not in exceptions:assert digest==old['protected_meshes'][name],('R39 source mesh changed',name)
    # The unchanged builder plus within-run hashes protect both shields. Test
    # repeated builds against the actual surface to diagnose index-only drift.
    shield_checks={}
    for name in exceptions:
        actual=bpy.data.objects[name]
        fixture=base.br.build_cap() if name=='BR_Felt_Cap' else base.cs.build(name+'_R40_SurfaceFixture')
        assert shield_surface(actual)==shield_surface(fixture),('shield surface changed',name)
        shield_checks[name]={'matches_fresh_original_builder_surface':True,
            'vertex_count':len(actual.data.vertices),'face_count':len(actual.data.polygons),
            'raw_ordered_hash_matches_R39':report['protected_meshes'][name]==old['protected_meshes'][name]}
        bpy.data.objects.remove(fixture,do_unlink=True)
    assert report['material_signatures']==old['material_signatures'],'R39 materials changed'
    for a,b in zip(report['checks'],old['checks']):
        for key in ('phase','body_and_right_arm_solve','left_original_fist_error_m','right_spear_palm_error_m','seat'):
            assert a[key]==b[key],('protected R39 motion changed',key,a['phase'])
    report['source_sha256'][str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    report['rein_checks']=CHECKS[:-1] # final restore pose was checked separately
    report['shield_surface_checks']=shield_checks
    assert len(report['rein_checks'])==18
    report['scope']='R39 motion, kit, hands, grip and materials unchanged; only reins mesh attachment moved from right palm to horse-fixed saddle drape.'
    report['coverage']+=' Reins/horse triangle pairs and centerline distance to both palm sockets checked at 18 phases; exact R39 pose/seat/arm diagnostics compared. Continuous contacts and complete hand surface clearance remain untested.'
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R40 free reins complete',flush=True)

if __name__=='__main__':main()
