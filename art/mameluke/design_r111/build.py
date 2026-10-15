"""Replay whole existing attacks, preserve fitted recipient anatomy and original hands."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
cap=read('design_r111/capture_receipt.json');cache={}
profiles=read('design_r111/source_profiles.json');native=read('design_r111/native_control_projection.json');native_controls={}
for k,v in native.items():
    assert sha(v['cache'])==v['cache_sha256'] and v['out_of_bounds_source_samples']==0
    with np.load(v['cache']) as bank:native_controls[k]=bank['euler']
for k,z in cap.items():
    assert sha(z['cache'])==z['cache_sha256']
    with np.load(z['cache']) as d:cache[k]={n:d[n] for n in d.files}
style=sys.argv[sys.argv.index('--')+1];assert style in BANKS
z=BANKS[style];assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene'])
idles=json.loads(bpy.context.scene['Mameluke_R108_presets'])
initial=idles[style+('_saber_relaxed' if style=='scale' else '_lance_relaxed')]
old.activate(initial);a.frame(1)
r=bpy.data.objects[a.ACTOR];h=bpy.data.objects[a.HORSE]
before=a.snapshot();bindings=old.binding_state();base={b.name:b.matrix_basis.copy() for b in r.pose.bones};rig0=r.matrix_world.copy()
fitted_shield_mount=mat((r.matrix_world@r.pose.bones['lowerarm_l'].matrix).inverted()@bpy.data.objects[a.SHIELD].matrix_world)
# A combat source includes its original action-specific native guard. Retain the
# R108 actor and its idle guard unmodified; attach the unchanged current artwork
# to a separate identical-rest rig with the selected original combat profile.
original_rig=r;original_name=r.name
r=original_rig.copy();r.data=original_rig.data.copy();r.name='Mameluke_R111_Current_Outfit_Melee_Rig';bpy.context.scene.collection.objects.link(r);r.animation_data_clear()
for b in r.pose.bones:
    for q in b.constraints:
        if getattr(q,'target',None)==original_rig:q.target=r
remapped=[]
for ob in list(bpy.context.scene.objects):
    if ob in [original_rig,r]:continue
    for m in ob.modifiers:
        if m.type=='ARMATURE' and m.object==original_rig:m.object=r;remapped.append([ob.name,'Armature',m.name])
    if ob.parent==original_rig:ob.parent=r;remapped.append([ob.name,'parent',ob.parent_bone])
a.ACTOR=r.name;original_rig.hide_render=True
assert a.g.rest(r)==a.g.rest(original_rig)
assert all(a.err(r.pose.bones[n].matrix_basis,m)<2e-5 for n,m in base.items())
write(style+'_action_rig_binding.json',{'original_actor':original_name,'action_actor':r.name,'original_native_profile':json.loads(original_rig['cataphract_arm_guard_setup']),'binding_remaps':remapped,'source_profiles':{k:v['profile_sha256'] for k,v in profiles.items()},'scope':'Original actor/rest/constraints preserved. Current original meshes/materials/weights retained; only armature/rigid parenting switched to identical-rest action rig. Exact separately approved saber source profiles and existing lance source profiles selected per action, not widened after trial.'})
neutral=cache['neutral'];neutral_names=list(neutral['names']);neutral_basis={n:Matrix(neutral['basis'][0,j]) for j,n in enumerate(neutral_names)}
whole=CHAIN+['pelvis','clavicle_r','thigh_l','thigh_r']
allowed=set(whole+CTRL)
for k,d in cache.items():
    if k=='neutral':continue
    assert set(cap[k]['moving_bones'])<=allowed,(k,'Unexpected source motion',set(cap[k]['moving_bones'])-allowed)
    for n in [*whole,*CTRL,'upperarm_r','lowerarm_r','hand_r']:
        assert cap[k]['rest'][n]==a.g.rest(r)[n],(k,n,'Source/current native rest mismatch')
    assert cap[k]['horse_rest']==a.g.rest(h)
    for n in whole:
        j=list(d['names']).index(n)
        assert a.err(d['basis'][:,j,:3,3],neutral_basis[n].translation)<2e-5,(k,n,'Unplanned local joint translation')
        assert max(a.err(Matrix(m).decompose()[2],base[n].decompose()[2]) for m in d['basis'][:,j])<2e-5
fingers={n:mat(r.pose.bones[n].matrix_basis) for n in old.FINGERS(r)};assert len(fingers)==40
for ac in bpy.data.actions:ac.use_fake_user=True
# Each original native source has its own fully baked breathing-horse underlap.
# Keep originals intact; append only this world-space garment and map its slots
# to the current outfit roles, never import the old actor/body/material setup.
patches={};material=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap'].material_slots[0].material
for key,src in SOURCES.items():
    with bpy.data.libraries.load(src['scene'],link=False) as (library,dest):dest.objects=['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
    ob=dest.objects[0];assert ob is not None and ob.parent is None and len(ob.material_slots)==1
    ob.name='Mameluke_R111_Underlap_'+key;bpy.context.scene.collection.objects.link(ob)
    ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=material;ob.hide_render=True;ob.hide_set(False);patches[key]=ob.name
bpy.context.scene['Mameluke_R111_underlaps']=json.dumps(list(patches.values()))
presets={};expected={};checks={};all_failures=[]
for key,src in SOURCES.items():
    d=cache[key];names=list(d['names']);phases=d['phases'];loadout=src['loadout'];ident=style+'_'+key
    for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]:
        ob=bpy.data.objects[n];ob.animation_data_create();ob.animation_data.action=None
    a.frame(1)
    current_mounts=idles[style+'_lance_relaxed']['mounts']
    mounts={a.SHIELD:cap['neutral']['mounts'][a.SHIELD],a.SWORD:cap[key]['mounts'][a.SWORD] if loadout=='saber' else current_mounts[a.SWORD],LANCE:cap[key]['mounts'][LANCE] if loadout=='lance' else current_mounts[LANCE]}
    # The fitted shield mount is measured on the current actor, not the old arm.
    mounts[a.SHIELD]=fitted_shield_mount
    p={'id':ident,'actor':r.name,'style':style,'loadout':loadout,'stroke':key,'end':src['frames']+1,'fps':40,'duration_seconds':src['frames']/40,'actions':{},'mounts':mounts,'underlap':patches[key],'source':src,'source_guard_profile':profiles[key]['profile'],'source_guard_profile_sha256':profiles[key]['profile_sha256']}
    for ob in [r,h]:
        ac=bpy.data.actions.new('R111_'+ident+'_'+ob.name);ac.use_fake_user=True;ob.animation_data.action=ac;p['actions'][ob.name]=ac.name
    for n in [a.SWORD,a.SHIELD,LANCE]:p['actions'][n]=None
    activate(p);previous={};samples=[];audit=[];contacts=[];scope=old.cuff_scope(style)
    metal='Mameluke_R88_Cataphract_R83_Full_Original_boots' if style=='scale' else 'Mameluke_R102_Lamellar_Cataphract_Varangian_Bracers_Greaves_Boo'
    for i,f in enumerate(phases):
        a.frame(float(f));h.matrix_world=Matrix(d['horse_world'][i])
        for b,m in zip(h.pose.bones,d['horse_basis'][i]):b.matrix_basis=Matrix(m)
        for n,m in base.items():r.pose.bones[n].matrix_basis=m
        for n in whole:
            loc,rot,scale=base[n].decompose();source=Matrix(d['basis'][i,names.index(n)])
            delta=source.to_quaternion()@neutral_basis[n].to_quaternion().inverted()
            r.pose.bones[n].matrix_basis=Matrix.LocRotScale(loc,delta@rot,scale)
        for j,n in enumerate(CTRL):r.pose.bones[n].rotation_euler=native_controls[key][i,j]
        r.matrix_world=Matrix(d['actor_world'][i])@Matrix(neutral['actor_world'][0]).inverted()@rig0
        bpy.context.view_layer.update();limits(r)
        errors={'unchanged_limbs_fingers':max(a.err(r.pose.bones[n].matrix_basis,m) for n,m in base.items() if n not in allowed),'source_right_controls':max(a.err(r.pose.bones[n].matrix_basis,d['basis'][i,names.index(n)]) for n in CTRL),'source_horse_basis':a.err([b.matrix_basis for b in h.pose.bones],d['horse_basis'][i]),'source_horse_surface':a.err(a.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']),d['horse_surface'][i]),'source_underlap_surface':a.err(a.surface(bpy.data.objects[p['underlap']]),d['patch_surface'][i]),'original_fingers':max(a.err(r.pose.bones[n].matrix_basis,m) for n,m in fingers.items()),'original_joint_translations':max(a.err(r.pose.bones[n].location,m.translation) for n,m in base.items()),'original_bone_scales':max(a.err(r.pose.bones[n].scale,m.decompose()[2]) for n,m in base.items())}
        for n,b in [(a.SWORD,'hand_r' if loadout=='saber' else 'pelvis'),(a.SHIELD,'lowerarm_l'),(LANCE,'hand_r')]:errors[n+'_mount']=a.err((r.matrix_world@r.pose.bones[b].matrix).inverted()@bpy.data.objects[n].matrix_world,p['mounts'][n])
        assert max(errors.values())<2e-5,(ident,f,errors);audit.append(errors)
        if (f-1)%5==0 or i==len(phases)-1:
            cuff=old.cuff_contacts(scope);weapon=old.weapon_contacts(loadout)
            row={'frame':float(f),'cuff':cuff,'weapon':weapon};contacts.append(row)
            if cuff[metal]['exposed_hand_crossings'] or weapon['unintended_crossings'] or weapon['weapon_floor_m']<=-.002:all_failures.append({'id':ident,**row})
        samples.append({'basis':np.array([b.matrix_basis for b in r.pose.bones]),'horse_basis':np.array([b.matrix_basis for b in h.pose.bones]),'posed':np.array([b.matrix for b in r.pose.bones]),'world':np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])})
        for ob in [r,h]:
            a.key(ob,float(f),previous)
            for b in ob.pose.bones:a.key(b,float(f),previous)
        limits(r)
        if i%40==0:print('## complete source melee',ident,float(f),flush=True)
    for ob in [r,h]:
        for fc in ob.animation_data.action.fcurves:
            for point in fc.keyframe_points:point.interpolation='LINEAR'
    seam={k:a.err(samples[0][k],samples[-1][k]) for k in samples[0]};assert max(seam.values())<2e-5,(ident,'Source recovery must close',seam)
    expected[ident]=samples;presets[ident]=p
    checks[ident]={'samples':len(phases),'maximum_source_errors':{k:max(x[k] for x in audit) for k in audit[0]},'seam_errors':seam,'contacts':contacts,'body_transfer_bones':whole,'source_mount_variation':cap[key]['mount_variation']}
protected=a.verify_protected(before)
activate(next(iter(presets.values())))
bpy.context.scene['Mameluke_R111_presets']=json.dumps(presets);bpy.context.scene['Mameluke_R111_review']='pending'
path=O/('Mameluke_R111_'+style.title()+'_Melee'+('_FAILED_FIT_PROBE' if all_failures else '')+'.blend')
assert not path.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);digest=sha(path)
bpy.ops.wm.open_mainfile(filepath=str(path));a.verify_protected(before)
for ident,p in presets.items():
    activate(p);r=bpy.data.objects[a.ACTOR];h=bpy.data.objects[a.HORSE];maxima={k:0 for k in ['basis','horse_basis','posed','world']}
    for i,f in enumerate(cache[p['stroke']]['phases']):
        a.frame(float(f));limits(r)
        now={'basis':[b.matrix_basis for b in r.pose.bones],'horse_basis':[b.matrix_basis for b in h.pose.bones],'posed':[b.matrix for b in r.pose.bones],'world':[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]}
        for k in maxima:maxima[k]=max(maxima[k],a.err(now[k],expected[ident][i][k]))
    assert max(maxima.values())<2e-5,(ident,maxima);checks[ident]['saved_reopened_errors']=maxima
    print('## saved complete melee replay',ident,maxima,flush=True)
write(style+'_scene_receipt'+('_FAILED_FIT_PROBE' if all_failures else '')+'.json',{'scene':str(path),'scene_sha256':digest,'appearance':z,'sources':SOURCES,'presets':presets,'checks':checks,'protected':protected,'failed_fit_samples':all_failures,'scope':'Complete source timing and full pelvis/spine/head/clavicle/right-arm/thigh action on fitted current anatomy. Original forty finger controls, meshes, limits and shader data unchanged. Native horse breath and exact source underlap, actual held-weapon/cuff observations every5 frames. Source legacy lance mount rounding replaced by a fixed true bone-parent mount. Sampled, not continuous contact certification.','author_review':'pending','installed':False})
assert not all_failures,('Physical fit probe failed; retained saved candidate/contacts',len(all_failures))
print('## native complete melee bank',style,digest,flush=True)
