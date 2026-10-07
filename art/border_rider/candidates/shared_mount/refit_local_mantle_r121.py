"""Fresh native cloth on the exact frozen accepted rider capture; no reposing."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import mantle_motion_r89 as recipe
import teardrop_option_r90 as kite
base=recipe.base;OUT=recipe.OUT;WORK=recipe.WORK
# Optional R93 hooks: (selections,armor,armstates,rest_local,chest_transforms) ->
# armour hull selections, and (enable,armor,armstates,clock) adding exact
# colliders outside the input-fit hulls. None keeps the R89/R92 colliders.
ARMOUR_SELECTIONS=None
EXTRA_COLLIDERS=None
# Optional per-collider outer thickness by name fragment (R95: the round shield
# 'VikingShiel' 0.02 m keeps the cape off its inner face). Empty = 0.004 for all.
COLLISION_THICKNESS={}
# The R60 slung-spear allowance applies to bow actions only; lance-in-hand
# actions (R112+: cheer, thrusts, deaths) set this False.
SPEAR_CARRY=True
# Pre-physics input-fit limit. 0.09 m for the bow actions; a lance action whose
# first pose draws an arm back (R112 cheer) may need the cape draped further out.
FIT_LIMIT_M=.09
# One-shot actions (R114 deaths): >0 plays the capture once, then holds its last
# sample this many frames on a ground collider; no repeated cycles or loop.
ONE_SHOT_HOLD=0

def rigid(a,b):
    ac=a.mean(axis=0);bc=b.mean(axis=0);u,d,vt=np.linalg.svd((a-ac).T@(b-bc))
    r=vt.T@u.T
    if np.linalg.det(r)<0:vt[-1]*=-1;r=vt.T@u.T
    t=bc-r@ac;m=Matrix.Identity(4)
    for i in range(3):
        for j in range(3):m[i][j]=float(r[i,j])
        m[i][3]=float(t[i])
    assert np.abs(a@r.T+t-b).max()<5e-6
    return m

def states(o):
    return [np.array([tuple(v.co) for v in k.data],dtype=np.float32) for k in o.data.shape_keys.key_blocks]

def planes(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles()
    co=np.array([tuple(v.co) for v in mesh.vertices]);tris=np.array([tuple(t.vertices) for t in mesh.loop_triangles])
    centers=co[tris].mean(axis=1);normal=np.cross(co[tris[:,1]]-co[tris[:,0]],co[tris[:,2]]-co[tris[:,0]])
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    normal[np.sum(normal*(co.mean(axis=0)-centers),axis=1)>0]*=-1
    offsets=np.sum(centers*normal,axis=1);ev.to_mesh_clear()
    return normal,offsets

def main():
    # 'round' (R92, author 2026-10-05 kept the round shield): full six-cycle bake
    # with the original round shield as collider and no R90 teardrop.
    mode=sys.argv[sys.argv.index('--')+1];assert mode in ('probe','full','round')
    recipe_sha=recipe.sha(Path(__file__))
    candidates=[OUT/(recipe.SHOT+'_capture_receipt.json'),OUT/'rejected_full_hull_receipt.json']
    old=next((json.loads(p.read_text()) for p in candidates if p.exists() and
        json.loads(p.read_text())['candidate_sha256']==recipe.sha(bpy.data.filepath)),None)
    assert old is not None,'Open the hash-linked protected riding capture, not an arbitrary model scene'
    scene=bpy.context.scene;scene.frame_set(1);clock=bpy.data.objects['BR_R89_Native_Clock']
    cape=bpy.data.objects['BR_R89_Mantle_Native'];original=states(cape);transforms=[rigid(original[0],row) for row in original]
    donor=json.loads((OUT.parent/'mantle_neck_r60/receipt.json').read_text());assert recipe.sha(donor['candidate'])==donor['candidate_sha256']
    with bpy.data.libraries.load(donor['candidate'],link=False) as (src,dst):
        dst.objects=['BR_R58_Mantle | baked native cloth display','BR_R58_Mantle | native cloth']
    obj,pattern=dst.objects
    source=np.array([tuple(v.co) for v in obj.data.shape_keys.key_blocks[-1].data],dtype=np.float32)
    delta=rigid(source,original[0])
    cut=np.array([tuple(v.co) for v in pattern.data.vertices],dtype=np.float32).reshape(15,49,3)
    rawcut=cut.copy()
    for j in range(1,15):
        # Front panels end at the shoulders; keep the complete sewn neckline.
        opening=22+(85-22)*min(j/6,1)
        for i in range(49):
            angle=opening+(360-2*opening)*i/48;position=(angle-22)/316*48
            a=int(position);b=min(a+1,48);u=position-a
            cut[j,i]=rawcut[j,a]*(1-u)+rawcut[j,b]*u
    input_pattern=np.array([tuple(delta@Vector(v)) for v in cut.reshape(-1,3)],dtype=np.float32)
    bpy.data.objects.remove(obj,do_unlink=True);bpy.data.objects.remove(pattern,do_unlink=True)
    display=bpy.data.objects.get('BR_R89_Native_Cloth_Display')
    if display:bpy.data.objects.remove(display,do_unlink=True)
    for m in list(cape.modifiers):cape.modifiers.remove(m)
    cape.hide_render=False;cape.hide_set(False)
    collection=bpy.data.collections.new('BR_R89_Segmented_Collision');scene.collection.children.link(collection)
    for obj in list(bpy.data.objects):
        if obj.name.startswith('BR_R89_Closed_'):bpy.data.objects.remove(obj,do_unlink=True)
        else:
            for m in list(obj.modifiers):
                if m.type=='COLLISION' and m.name.startswith('R89'):obj.modifiers.remove(m)
    colliders=[];closed=[]
    def enable(o,kind):
        if o.name not in collection.objects:collection.objects.link(o)
        m=o.modifiers.new('R89 actual enabled cloth collision','COLLISION');m.show_viewport=m.show_render=True
        o.collision.thickness_outer=next((v for k,v in COLLISION_THICKNESS.items() if k in o.name),.004);o.collision.thickness_inner=.002;o.collision.cloth_friction=.15
        o.collision.use_culling=False
        o.hide_render=False;o.hide_set(False)
        colliders.append(dict(name=o.name,kind=kind,vertices=len(o.data.vertices)))
    armor=bpy.data.objects['BR_R89_Display_Warrior_Part_Upper'];armstates=states(armor)
    co=np.array([tuple(delta.inverted()@Vector(v)) for v in armstates[0]])
    selections={'torso':np.flatnonzero((np.abs(co[:,0])<.19)&(co[:,2]<2.025)),
        'left_shoulder':np.flatnonzero((co[:,0]>.145)&(co[:,2]>1.77)&(co[:,2]<2.075)),
        'right_shoulder':np.flatnonzero((co[:,0]<-.145)&(co[:,2]>1.77)&(co[:,2]<2.075)),
        'hood_neck':np.flatnonzero((np.abs(co[:,0])<.18)&(co[:,2]>=2.025)&(co[:,2]<2.13)),
        'hood_head':np.flatnonzero((np.abs(co[:,0])<.18)&(co[:,2]>=2.13))}
    if ARMOUR_SELECTIONS:selections=ARMOUR_SELECTIONS(selections,armor,armstates,co,transforms)
    for role,ids in selections.items():
        hull,rows=recipe.hull_copy(armor,armstates,list(ids),'BR_R89_Closed_'+role)
        recipe.keys(hull,rows,clock);enable(hull,role);closed.append(hull)
    arms=bpy.data.objects['BR_R89_Display_'+base.warrior.ARMS];original_arms=bpy.data.objects[base.warrior.ARMS]
    for side in 'lr':
        group=original_arms.vertex_groups['upperarm_'+side]
        ids=[v.index for v in original_arms.data.vertices if any(g.group==group.index and g.weight>.3 for g in v.groups)]
        hull,rows=recipe.hull_copy(arms,states(arms),ids,'BR_R89_Closed_UpperArm_'+side)
        recipe.keys(hull,rows,clock);enable(hull,'actual upper arm');closed.append(hull)
    if EXTRA_COLLIDERS:EXTRA_COLLIDERS(enable,armor,armstates,clock)
    if ONE_SHOT_HOLD:
        # Ground under the falling rider/horse: the standing horse's lowest hoof.
        hooves=states(next(o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_') and o.get('source_object')=='Kenchoo_Body_CC0_Gaits_PROOF'))[0]
        z=float(hooves[:,2].min());mesh=bpy.data.meshes.new('BR_R114_Ground')
        mesh.from_pydata([(-6,-6,z),(6,-6,z),(6,6,z),(-6,6,z)],[],[(0,1,2,3)])
        ground=bpy.data.objects.new('BR_R114_Ground',mesh);scene.collection.objects.link(ground)
        enable(ground,'ground plane at the standing hooves');ground.hide_render=True
    kite_fitting=None;kite_display=None
    if mode=='full':
        settings=json.loads((kite.OUT/'fitting_parameters.json').read_text())['chosen'];assert settings
        catalog=json.loads(kite.CATALOG.read_text());chi=next(e for e in catalog['entries'] if e['key']=='almond_kite/chi_rho_gold')
        wood=next(o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_') and 'VikingShieldWood' in o.name)
        original_wood=bpy.data.objects[wood['source_object']]
        original_parts=[bpy.data.objects[row['name']].get('source_object') for row in old['colliders'] if 'VikingShiel' in row['name']]
        original_parts=[bpy.data.objects[name] for name in original_parts]
        handle=next(o for o in original_parts if 'Handle' in o.name)
        rim=next(o for o in original_parts if 'RIm' in o.name)
        fake=dict(shield=original_wood.parent,shieldparts=[handle,original_wood,rim])
        root,board,paint,kite_fitting=kite.append_option(fake,chi,**settings)
        wood_states=states(wood);mounts=[rigid(wood_states[0],row) for row in wood_states]
        kite_display=[]
        for raw in (board,paint):
            frozen=recipe.garment.world_copy(raw);frozen.name='BR_R89_Display_'+raw.name
            coordinates=recipe.coords(frozen)
            recipe.keys(frozen,[np.array([tuple(m@Vector(v)) for v in coordinates],dtype=np.float32) for m in mounts],clock)
            raw.hide_render=True;kite_display.append(frozen)
        for obj in (wood,next(o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_') and 'VikingShielRIm' in o.name)):
            if obj.animation_data and obj.animation_data.action:
                for fc in list(obj.animation_data.action.fcurves):
                    if fc.data_path=='hide_render':obj.animation_data.action.fcurves.remove(fc)
            obj.hide_render=True
    # R60 already required this carry-only allowance for the mantle. Restore
    # it in the current shot capture; do not change an active melee palm mount.
    spear=next(o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_') and o.get('source_object')=='BR_Spear')
    carry_offset=Vector(donor['slung_spear_display_offset_m']) if SPEAR_CARRY else Vector((0,0,0))
    for key,m in zip(spear.data.shape_keys.key_blocks,transforms):
        shift=(m@delta).to_3x3()@carry_offset
        key.data.foreach_set('co',np.array([tuple(v.co+shift) for v in key.data],dtype=np.float32).ravel())
    for row in old['colliders']:
        if row['kind']=='exact animated equipment/horse surface':
            if kite_display and ('VikingShieldWood' in row['name'] or 'VikingShielRIm' in row['name']):continue
            enable(bpy.data.objects[row['name']],row['kind'])
    if kite_display:
        for obj in kite_display:enable(obj,'exact new teardrop surface on unchanged forearm clock')
    scene.frame_set(0);scene.frame_set(1)
    trees=[base.bm.tree_of([o]) for o in closed];constraints=[planes(o) for o in closed]
    fitted=input_pattern.copy();before=[];projection_counts={o.name:0 for o in closed}
    # R121: only nearby/containing convex hulls. The old radial union ray could
    # project a shoulder panel to a distant arm which did not contain that panel.
    centers=[np.array([tuple(v.co) for v in o.data.vertices]).mean(axis=0) for o in closed]
    for i,row in enumerate(fitted):
        point=Vector(row)
        before.append(any(np.max(normals@np.array(point)-offsets)<-.0005 for normals,offsets in constraints))
        for iteration in range(12):
            changed=False
            for obj,tree,(normals,offsets),center in zip(closed,trees,constraints,centers):
                inside=np.max(normals@np.array(point)-offsets)<0
                hit,normal,face,distance=tree.find_nearest(point)
                assert hit is not None, 'Missing local hull surface'
                if not inside and distance>=.012:continue
                normal=normal.normalized()
                if normal.dot(hit-Vector(center))<0:normal=-normal
                target=hit+normal*.012
                if (target-point).length>1e-6:
                    point=target;changed=True;projection_counts[obj.name]+=1
            if not changed:break
        assert all(np.max(normals@np.array(point)-offsets)>=-.0005 for normals,offsets in constraints),('Unresolved input hull penetration',i)
        fitted[i]=point
    displacement=np.linalg.norm(fitted-input_pattern,axis=1)
    fit=dict(penetrating_vertices=sum(before),maximum_pattern_fit_m=float(displacement.max()),
        maximum_neckline_fit_m=float(displacement[:49].max()),inside_test='R121 local nearest-surface projection only for containing or within-12mm hulls; all enabled colliders preserved', projection_counts=projection_counts,
        input='R60 native cut with widened front opening below the sewn neckline; unfurled back hem')
    (OUT/'saved_segmented_input_fit.json').write_text(json.dumps(fit,indent=2))
    print('## R89 saved input fit',fit,flush=True)
    fit['limit_m']=FIT_LIMIT_M
    assert fit['maximum_pattern_fit_m']<FIT_LIMIT_M and fit['maximum_neckline_fit_m']<.05,fit
    for key,m in zip(cape.data.shape_keys.key_blocks,transforms):
        key.data.foreach_set('co',np.array([tuple(m@Vector(v)) for v in fitted],dtype=np.float32).ravel())
    cape.data.vertices.foreach_set('co',fitted.ravel());cape.data.update();scene.frame_set(0);scene.frame_set(1)
    cloth=cape.modifiers.new('R89 fresh native gravity cloth','CLOTH');cfg=cloth.settings
    cfg.quality=10;cfg.mass=.3;cfg.air_damping=10;cfg.bending_stiffness=.12
    cfg.tension_damping=15;cfg.compression_damping=15;cfg.shear_damping=15;cfg.bending_damping=8
    cfg.vertex_group_mass=cape.vertex_groups[0].name;cfg.pin_stiffness=1;cfg.use_dynamic_mesh=False
    cfg.effector_weights.wind=0;cfg.effector_weights.turbulence=0;cfg.use_pressure=False
    cc=cloth.collision_settings;cc.use_collision=True;cc.collection=collection;cc.distance_min=.007
    cc.collision_quality=6;cc.friction=.15;cc.use_self_collision=True;cc.self_distance_min=.004
    # N samples per motion cycle: 120 for the 4 s actions, recipe.COUNT for longer ones (R111 idle).
    N=recipe.COUNT=old.get('cycle_samples',recipe.COUNT)
    cycles=1 if ONE_SHOT_HOLD else 6;span=N+ONE_SHOT_HOLD if ONE_SHOT_HOLD else N
    end=91 if mode=='probe' else 91+(span if ONE_SHOT_HOLD else cycles*N);scene.frame_start=1;scene.frame_end=end
    if mode!='probe' and ONE_SHOT_HOLD:
        # Play once, then hold the last captured sample (and its visibility).
        visibility=[]
        for obj in bpy.data.objects:
            if obj.animation_data and obj.animation_data.action:
                fc=obj.animation_data.action.fcurves.find('hide_render')
                if fc:visibility.append((obj,bool(fc.evaluate(91+N-1)>.5)))
        for j in range(N-1,span+1):
            clock['sample']=float(N-1);clock.keyframe_insert(data_path='["sample"]',frame=91+j)
            for obj,value in visibility:
                obj.hide_render=value;obj.keyframe_insert(data_path='hide_render',frame=91+j)
        for fc in clock.animation_data.action.fcurves:
            for point in fc.keyframe_points:point.interpolation='LINEAR'
        scene.frame_set(0);scene.frame_set(1)
    elif mode!='probe':
        # Repeat the exact existing native actor samples and visibility events;
        # never hold the final body pose while claiming later cloth cycles.
        visibility=[]
        for obj in bpy.data.objects:
            if obj.animation_data and obj.animation_data.action:
                fc=obj.animation_data.action.fcurves.find('hide_render')
                if fc:visibility.append((obj,[bool(fc.evaluate(91+i)>.5) for i in range(N)]))
        for j in range(recipe.CYCLES*N,cycles*N+1):
            clock['sample']=float(j%N);clock.keyframe_insert(data_path='["sample"]',frame=91+j)
            for obj,values in visibility:
                obj.hide_render=values[j%N];obj.keyframe_insert(data_path='hide_render',frame=91+j)
        for fc in clock.animation_data.action.fcurves:
            for point in fc.keyframe_points:point.interpolation='LINEAR'
        scene.frame_set(0);scene.frame_set(1)
    cloth.point_cache.frame_start=1;cloth.point_cache.frame_end=end;cloth.point_cache.use_disk_cache=True
    cloth.point_cache.name='R89_Segmented_'+mode+'_'+recipe.sha(Path(__file__))[:8]
    WORK.mkdir(parents=True,exist_ok=True);pre=recipe.SHOT.split('_')[0];stem=pre+('_probe' if mode=='probe' else '_full_cycles6')
    candidate=WORK/(stem+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    with bpy.context.temp_override(object=cape,active_object=cape,point_cache=cloth.point_cache):bpy.ops.ptcache.bake(bake=True)
    assert cloth.point_cache.is_baked
    native=[]
    for frame in range(1,end+1):
        scene.frame_set(frame);co,tr=base.hc.ac.world_mesh(cape);assert co.shape==(735,3) and np.isfinite(co).all();native.append(co.astype(np.float32))
    arrays=np.array(native);path=WORK/(stem+'_native.npz');np.savez_compressed(path,world=arrays)
    for obj in closed:obj.hide_render=True
    show=recipe.garment.world_copy(cape);show.name='BR_R89_Native_Cloth_Display'
    for i,row in enumerate(arrays):
        key=show.shape_key_add(name='Basis' if i==0 else f'Native cloth {i:04d}');key.data.foreach_set('co',row.ravel());key.interpolation='KEY_LINEAR'
    show.data.shape_keys.use_relative=False;show.data.shape_keys.driver_add('eval_time').driver.expression=f'min(max(frame-1,0),{end-1})*10'
    sub=show.modifiers.new('Native cloth surface subdivision','SUBSURF');sub.levels=sub.render_levels=1
    solid=show.modifiers.new('Woven cloth thickness','SOLIDIFY');solid.thickness=.002;solid.offset=0;cape.hide_render=True
    start=91 if mode=='probe' else end-span
    targets={'armor':armor,'arms':arms}
    for key,source_name in (('horse','Kenchoo_Body_CC0_Gaits_PROOF'),('quiver','BR_Quiver'),('spear','BR_Spear')):
        targets[key]=next(o for o in bpy.data.objects if o.name.startswith('BR_R89_Display_') and o.get('source_object')==source_name)
    targets['shield']=kite_display[0] if kite_display else next(o for o in collection.objects if 'VikingShieldWood' in o.name)
    checks=[]
    for frame in range(start,end+1):
        scene.frame_set(frame);checks.append(dict(frame=frame,triangle_pairs={k:base.bm.crossings([show],base.bm.tree_of([obj])) for k,obj in targets.items()}))
    result={**old,'candidate':str(candidate),'candidate_sha256':None,'native_samples':str(path),
        'native_samples_sha256':recipe.sha(path),'start':start,'end':end,'input_fit':fit,'colliders':colliders,
        'contacts':checks,'max_contacts':{k:max(r['triangle_pairs'][k] for r in checks) for k in targets},
        'cloth_loop_seam_m':None if mode=='probe' else float(np.linalg.norm(arrays[-1]-arrays[start-1],axis=1).max()),
        'frozen_rider_source_sha256':old['candidate_sha256'],'frames':{},'preflight_only':mode=='probe',
        'carry_spear_offset_donor_m':list(carry_offset),'carry_offset_scope':'Back carry only in these bow shots; no active hand/melee mount changed',
        'teardrop_fitting':kite_fitting,
        'solver':dict(quality=10,collision_quality=6,collision_margin_m=.007,self_collision=True),
        'native_frame_count':end,'settling_frames':90,'motion_cycles':0 if mode=='probe' else cycles,
        'solver_damping':dict(air=10,tension=15,compression=15,shear=15,bending=8,bending_stiffness=.12),
        'refit_recipe_sha256':recipe_sha,
        'author_review':'pending','installed':False}
    recipe.COUNT=span
    result.update(fps=recipe.FPS,cycle_samples=span,one_shot_hold_frames=ONE_SHOT_HOLD,native_cache_baked=True,exact_native_samples=True,wind=0,turbulence=0)
    scene.frame_start=start;scene.frame_set(start);bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    result['candidate_sha256']=recipe.sha(candidate)
    destination=OUT/(recipe.SHOT+('_preflight_receipt.json' if mode=='probe' else '_receipt.json'))
    destination.write_text(json.dumps(result,indent=2))
    print('## R89 segmented native cloth',mode,result['max_contacts'],'seam',result['cloth_loop_seam_m'],flush=True)
    if mode!='probe':recipe.render(recipe.SHOT,result)
    else:
        base.rs.setup_render(base.CFG,12);base.rs.setup_lights(base.CFG,base.CFG['lighting']['preset'])
        prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        scene.cycles.device='GPU';cam=base.hc.gk.ensure_camera('R89_Refit_Review')
        for view,d in {'front':(0,1,-.16),'back':(0,-1,-.16),'quarter':(-.8,-.6,-.16)}.items():
            base.hc.gk.aim_camera(cam,Vector((0,-.2,1.95)),Vector(d),1.75)
            base.hc.gk.render_png(cam,OUT/f'{recipe.SHOT}_preflight_{view}.png',(640,640))

if __name__=='__main__':main()
