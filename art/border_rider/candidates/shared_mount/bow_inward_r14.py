"""R14 bow-only roll about the existing palm grip, toward the inner forearm."""
import sys,json,math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rest_all_angles_r13 as r13
r12=r13.r12;r11=r12.r11;r10=r12.r10;r9=r12.r9;r6=r12.r6;base=r12.base
OUT=base.ART/'border_rider'/'review'/'bow_inward_r14'
ROLL_DEG=65.0 # Closest sampled inward roll clearing sleeve/tack; hand stays fixed.

def prepare():
    prior=json.loads((r13.OUT/'manifest.json').read_text())
    frozen={**prior['source_sha256'],**prior['additional_current_run_helper_sha256']}
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    for rel,expected in frozen.items():assert base.sha(base.REPO/rel)==expected,rel
    stage,frames,_=r6.prepare();r6.padded_materials();r9.thickening(stage)
    stage.sc.horse_rest();r11.rebuild(stage);r12.rebuild(stage)
    frames=[r10.frame(stage,f) for f in frames]
    return stage,frames,frozen

def adjust(stage,f,roll=ROLL_DEG):
    bow=f['bow_m']@Matrix.Rotation(math.radians(roll),4,'Z')
    assert (bow.translation-f['bow_m'].translation).length<1e-7
    assert (bow.to_3x3().col[2]-f['bow_m'].to_3x3().col[2]).length<1e-6
    # The hand/arm/fingers are deliberately unchanged. Only the round-grip bow
    # rolls. Rebuild rein ends from the same hand grip and horse bit anchors.
    grip=(f['pose'].m['hand_l']@stage.sc.grip['l']['socket']).translation
    bit=stage.kit['bit'];head=f['hp']['Head']
    reins=base.br.rein_path(head@bit[1],head@bit[-1],grip,bow)
    return {**f,'bow_m':bow,'reins':reins}

def direction(f):
    bow=f['bow_m'];g=bow.translation;axis=bow.to_3x3().col[2].normalized()
    elbow=f['pose'].head('lowerarm_l');wrist=f['pose'].head('hand_l')
    # Medial surface proxy: a point along the actual forearm shifted toward
    # the rider's torso. Used for direction/nearest-distance diagnostics only.
    mid=elbow*.35+wrist*.65
    medial=f['pose'].head('spine_03')-mid
    fore=(wrist-elbow).normalized();medial-=fore*medial.dot(fore);medial.normalize()
    inner=mid+medial*.035
    toward=inner-g;toward-=axis*toward.dot(axis);toward.normalize()
    string=(bow.to_3x3()@Vector((0,-1,0))).normalized()
    angle=math.degrees(math.atan2(axis.dot(string.cross(toward)),string.dot(toward)))
    return {'string_to_inner_forearm_angle_deg':abs(angle),'signed_target_roll_deg':angle,
            'inner_forearm_proxy_actor_m':list(inner),'string_side_actor':list(string)}

def contacts(stage):
    targets={'outfit':[base.warrior._STATE['display']], 'horse':[stage.sc.horse_mesh],
             'tack':[stage.kit['tack']],'quiver':[stage.kit['quiver']],'spear':[stage.kit['spear']]}
    results={}
    for name,obs in targets.items():
        tree=base.bm.tree_of(obs)
        for part in ('bow','bow_string'):
            results[f'{part}_{name}_pairs']=base.bm.crossings([stage.kit[part]],tree)
    # The string must also clear actual visible hands; wood/palm contact is
    # expected and retained, so it is recorded separately, not excluded silently.
    handtree=base.bm.tree_of([bpy.data.objects[base.warrior.ARMS]])
    results['string_visible_hands_pairs']=base.bm.crossings([stage.kit['bow_string']],handtree)
    results['bow_visible_hands_pairs']=base.bm.crossings([stage.kit['bow']],handtree)
    grip=stage.kit['bow'].matrix_world.translation
    far_hands=base.bm.tree_away([bpy.data.objects[base.warrior.ARMS]],grip,.060)
    results['bow_hands_outside_grip_pairs']=base.bm.crossings([stage.kit['bow']],far_hands)
    point=Vector(direction({'pose':stage._r14_pose,'bow_m':stage._r14_bow})['inner_forearm_proxy_actor_m'])
    point=stage.sc.rig.matrix_world@point
    near=base.bm.tree_of([stage.kit['bow_string']]).find_nearest(point)
    results['string_to_inner_proxy_mm']=near[3]*1000
    return results

def apply(stage,f):
    r10.apply(stage,f);stage._r14_pose=f['pose'];stage._r14_bow=f['bow_m']
    bpy.context.view_layer.update()

def main():
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'proof'
    OUT.mkdir(parents=True,exist_ok=True)
    stage,frames,frozen=prepare()
    if mode=='probe':
        rows=[]
        for deg in (0,60,65,70,75,80,85,90):
            for f in (frames[0],frames[11],frames[23]):
                changed=adjust(stage,f,deg);apply(stage,changed)
                row={'roll_deg':deg,'phase':f['p'],**direction(changed),**contacts(stage)};rows.append(row)
                print('## R14 probe',deg,f['p'],'angle',round(row['string_to_inner_forearm_angle_deg'],1),
                      'distance',round(row['string_to_inner_proxy_mm'],1),
                      'hits',sum(v for k,v in row.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs'),flush=True)
        (OUT/'probe.json').write_text(json.dumps(rows,indent=2));return
    protected={o.name:r12.fingerprint(o.data) for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh]}
    materials={m.name:r6.material_signature(m) for m in base.warrior._STATE['source'].data.materials}
    changed=[adjust(stage,f) for f in frames]
    views={'front':(0,1,-.15),'left':(-1,0,-.10),'front_left':(-1,1,-.22),'back_left':(-1,-1,-.18)}
    base.rs.setup_render(base.CFG,16 if mode=='loop' else 24)
    base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset']);bpy.context.scene.render.threads=2
    cam=base.hc.gk.ensure_camera('BowInwardR14_Review')
    def render(f,prefix):
        apply(stage,f)
        target=stage.sc.rig.matrix_world@((f['pose'].head('upperarm_l')+f['bow_m'].translation)*.5)
        for view,d in views.items():
            base.hc.gk.aim_camera(cam,target,Vector(d),1.4)
            base.hc.gk.render_png(cam,OUT/f'{prefix}_{view}.png',(640,640))
            print('## R14 rendered',prefix,view,flush=True)
    if mode=='proof':
        render(frames[0],'before');render(changed[0],'after')
        apply(stage,changed[0]);base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((-1,1,-.35)),3.9)
        base.hc.gk.render_png(cam,OUT/'whole_rider.png',(640,640))
    checks=[]
    for original,f in zip(frames,changed):
        assert f['pose'] is original['pose']
        apply(stage,original);before={**direction(original),**contacts(stage)}
        apply(stage,f);after={**direction(f),**contacts(stage)}
        checks.append({'phase':f['p'],'before':before,'after':after})
        assert all(v==0 for k,v in after.items() if k.endswith('_pairs') and k!='bow_visible_hands_pairs'),(f['p'],after)
        if mode=='loop' and f['p'] in base.bid.IDLE_TABLE:
            for view in ('front','front_left'):
                dest=OUT/'loop'/view/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                target=stage.sc.rig.matrix_world@((f['pose'].head('upperarm_l')+f['bow_m'].translation)*.5)
                base.hc.gk.aim_camera(cam,target,Vector(views[view]),1.5)
                base.hc.gk.render_png(cam,dest,(384,384))
            print('## R14 loop phase',f['p'],flush=True)
        if mode=='all' and f['p'] in base.bid.IDLE_TABLE:
            for i,view in enumerate(r13.VIEWS):
                dest=OUT/'frames'/view/f'{f["p"]:02d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
                a=math.radians(i*45)
                base.hc.gk.aim_camera(cam,Vector((0,0,1.4)),Vector((math.sin(a),math.cos(a),-math.tan(math.radians(30)))),3.9)
                base.hc.gk.render_png(cam,dest,(448,448))
            print('## R14 all angles phase',f['p'],flush=True)
    for o in [stage.kit['tack'],stage.kit['quiver'],stage.kit['bow'],stage.kit['bow_string'],base.warrior._STATE['source'],stage.sc.horse_mesh]:assert r12.fingerprint(o.data)==protected[o.name],o.name
    for m in base.warrior._STATE['source'].data.materials:assert r6.material_signature(m)==materials[m.name],m.name
    for rel,expected in frozen.items():assert base.sha(base.REPO/rel)==expected,rel
    (OUT/f'{mode}_manifest.json').write_text(json.dumps({'roll_deg':ROLL_DEG,'checks':checks,
        'source_sha256':frozen,'protected_mesh_hashes':protected,'material_signatures':materials,
        'all_rider_bone_matrices_preserved':True,'bow_grip_center_and_long_axis_preserved':True,
        'idle_table':base.bid.IDLE_TABLE,'entry_duration_ms':150,'views':r13.VIEWS,
        'phases_rendered':sorted(set(base.bid.IDLE_TABLE)) if mode=='all' else [],
        'duration_ms':len(base.bid.IDLE_TABLE)*150,
        'rendered_files':[str(p.relative_to(OUT)) for p in sorted((OUT/'frames').rglob('*.png'))] if mode=='all' else [],
        'additional_current_run_helper_sha256':{},'author_review':'pending','installed':False},indent=2))
    print('## R14 maximum contacts',{k:max(row['after'][k] for row in checks) for k in checks[0]['after'] if k.endswith('_pairs')},flush=True)

if __name__=='__main__':main()
