from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from mount_policy import source_mounts
import cuff_carry_fit
import core as current_core
import lamellar_cuff
cap=read('design_r110/capture_receipt.json');cache={}
for k,z in cap.items():
    assert sha(z['cache'])==z['cache_sha256']
    with np.load(z['cache']) as q:cache[k]={n:q[n] for n in q.files}
neutral=read('design_r98/capture_receipt.json')['idle'];assert sha(neutral['cache'])==neutral['cache_sha256'] and sha(neutral['source'])==neutral['sha256']
with np.load(neutral['cache']) as q:oldneutral={str(n):Matrix(m) for n,m in zip(q['rider_names'],q['rider'][0])}
for k,d in cache.items():
    assert set(cap[k]['moving_bones'])<=set(CHAIN)
    for n in CTRL:
        j=list(d['names']).index(n);assert np.max(np.abs(d['basis'][:,j]-d['basis'][0,j]))<2e-5
    for j,n in enumerate(cap[k]['display_order']):assert a.err(d['horse_display_'+str(j)],cache['saber']['horse_display_'+str(j)])<2e-5,('Horse source loadouts differ',n)
style=sys.argv[sys.argv.index('--')+1];z=BANKS[style];assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene'])
previous_presets=json.loads(bpy.context.scene['Mameluke_R109_presets']);activate(previous_presets[style+'_saber_walk']);a.frame(1)
r=bpy.data.objects[a.ACTOR];h=bpy.data.objects[a.HORSE];before=a.snapshot();bindings=old.binding_state()
rig0=r.matrix_world.copy();seat0=h.matrix_world@h.pose.bones['Torso2'].matrix;currentbase={b.name:b.matrix_basis.copy() for b in r.pose.bones}
for k,c in cap.items():
    assert a.g.rest(h)==c['horse_rest']
    for n in CHAIN+CTRL+['upperarm_r','lowerarm_r','hand_r']:assert a.g.rest(r)[n]==c['rest'][n],('Incompatible rest frame',n)
for ac in bpy.data.actions:ac.use_fake_user=True
role_overrides={
 'R50_Physics_Cataphract_R6_Front_Quarter_Armor':'Cataphract_R6_Front_Quarter_Armor',
 'Cataphract_R6_Front_Quarter_Armor_Simulated_Leather_Edges':'Cataphract_R15_Split_Front_Leather_Hem',
 'R50_Physics_Cataphract_R7_Hind_Quarter_Armor':'Cataphract_R7_Hind_Quarter_Armor',
 'Cataphract_R7_Hind_Quarter_Armor_Simulated_Leather_Edges':'Cataphract_R10_Hind_Leather_Hem',
 'R51c_Rehung_R6_Straps_Stirrups':'Cataphract_R6_Original_Straps_Stirrups',
 'Cataphract_R13_Upper_Tail_Lamellar_Closure_R52_Unchanged_R51j':'Cataphract_R13_Upper_Tail_Lamellar_Closure',
 'Cataphract_R13_Arched_Tail_Opening_Leather_R52_Unchanged_R51j':'Cataphract_R13_Arched_Tail_Opening_Leather',
 'Mameluke_R52_Surface_Anchored_Tail_Trim':'Cataphract_R13_Arched_Tail_Opening_Leather'}
mapping={};palette={};names=list(cap['saber']['display_order']);mats={}
for n in names:
    role=cap['saber']['display'][n]['original_role'];role=role_overrides.get(role,role);assert role in bpy.data.objects,('No current palette role',role)
    slots=[s.material for s in bpy.data.objects[role].material_slots];assert len(slots)==cap['saber']['display'][n]['slots'] and all(slots),(n,role)
    mats[n]=(role,slots)
hidden=[]
for ob in bpy.context.scene.objects:
    if ob.type not in ['MESH','CURVE']:continue
    if ob.name.startswith(('Cataphract_R','Kenchoo_','Mameluke_R109_Walk_')) or ob.name in ['BR_Tack','Mameluke_R56_Saddle_Rear_Coverage_Underlap']:
        if not ob.hide_render:hidden.append(ob.name)
        ob.hide_render=True
with bpy.data.libraries.load(cap['saber']['scene'],link=False) as (src,dst):dst.objects=list(names)
for i,(n,ob) in enumerate(zip(names,dst.objects)):
    assert ob is not None and ob.parent is None and not ob.constraints
    assert not any(m.type in ['ARMATURE','CLOTH'] for m in ob.modifiers),(n,'Source surface must be baked')
    ob.name='Mameluke_R110_Gallop_'+str(i).zfill(2);bpy.context.scene.collection.objects.link(ob);ob.hide_render=False;ob.hide_viewport=False;ob.hide_set(False)
    role,slots=mats[n]
    for j,ma in enumerate(slots):ob.material_slots[j].link='OBJECT';ob.material_slots[j].material=ma
    mapping[n]=ob.name;palette[ob.name]={'role':role,'materials':[ma.name for ma in slots],'hashes':[a.c.material_hash(ma) for ma in slots]}
presets={};expected={};checks={};cuff_pair=lamellar_cuff.create(current_core) if style=='lamellar' else None
for loadout in ['lance','saber']:
    d=cache[loadout];phases=d['phases'];ident=style+'_'+loadout+'_gallop';base={n:m.copy() for n,m in currentbase.items()}
    for n in CTRL:base[n]=Matrix(d['basis'][0,list(d['names']).index(n)])
    for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]:bpy.data.objects[n].animation_data_create();bpy.data.objects[n].animation_data.action=None
    p={'id':ident,'style':style,'loadout':loadout,'end':33,'fps':40,'duration_seconds':.8,'actions':{},'mounts':previous_presets[style+'_'+loadout+'_walk']['mounts'],'galloping_display':mapping}
    if cuff_pair:p['cuff_pair']=cuff_pair;p['original_cuff_geometry_sha256']=before['meshes'][cuff_pair['original']]
    for n in source_mounts(loadout):assert a.err(p['mounts'][n],cap[loadout]['mounts'][n])<2e-5,(n,'Approved active/stowed palm/hip mount differs')
    for ob in [r,h]:ac=bpy.data.actions.new('R110_'+ident+'_'+ob.name);ac.use_fake_user=True;ob.animation_data.action=ac;p['actions'][ob.name]=ac.name
    for n in [a.SWORD,a.SHIELD,LANCE]:p['actions'][n]=None
    activate(p);previous={};samples=[];audit=[];contacts=[];scope=lamellar_cuff.scope(current_core,p);bounds=[]
    for i,f in enumerate(phases):
        a.frame(float(f));h.matrix_world=Matrix(d['horse_world'][i])
        for b,m in zip(h.pose.bones,d['horse_basis'][i]):b.matrix_basis=Matrix(m)
        for n,m in base.items():r.pose.bones[n].matrix_basis=m
        for n in CHAIN:
            j=list(d['names']).index(n);delta=Matrix(d['basis'][i,j]).to_quaternion()@oldneutral[n].to_quaternion().inverted();loc,rot,scale=base[n].decompose();r.pose.bones[n].matrix_basis=Matrix.LocRotScale(loc,delta@rot,scale)
        r.matrix_world=Matrix(d['seat'][i])@seat0.inverted()@rig0;bpy.context.view_layer.update();limits(r)
        if i==0:
            if cuff_pair and loadout=='lance':
                geometry_fit=lamellar_cuff.apply(current_core,p);carry_fit={'selected_adjustment_deg':0,'original_source_wrist_preserved':True,'separate_native_cuff_fit':geometry_fit}
            else:carry_fit=cuff_carry_fit.fit(current_core,style,loadout,base,scope)
            write(style+'_'+loadout+'_carry_fit.json',carry_fit)
        errors={'fixed_current_limbs_fingers':max(a.err(r.pose.bones[n].matrix_basis,m) for n,m in base.items() if n not in CHAIN),'native_horse_basis':a.err([b.matrix_basis for b in h.pose.bones],d['horse_basis'][i]),'seat_relation':a.err((h.matrix_world@h.pose.bones['Torso2'].matrix).inverted()@r.matrix_world,seat0.inverted()@rig0)}
        for n,bo in [(a.SWORD,'hand_r' if loadout=='saber' else 'pelvis'),(a.SHIELD,'lowerarm_l'),(LANCE,'hand_r')]:errors[n+'_mount']=a.err((r.matrix_world@r.pose.bones[bo].matrix).inverted()@bpy.data.objects[n].matrix_world,p['mounts'][n])
        if i%8==0:
            for ob in bpy.context.scene.objects:
                if ob.type in ['MESH','CURVE'] and not ob.hide_render:
                    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());bounds.extend([list(e.matrix_world@Vector(v)) for v in e.bound_box])
            c=old.cuff_contacts(scope);metal=lamellar_cuff.metal(p)
            assert c[metal]['exposed_hand_crossings']==0,(ident,f,'Exposed hand metal',c)
            weapon=old.weapon_contacts(loadout);assert not weapon['unintended_crossings'] and weapon['weapon_floor_m']>-.002,(ident,f,weapon)
            contacts.append({'frame':float(f),'cuff':c,'weapon':weapon})
            errors['displayed_gallop_geometry']=max(a.err(a.surface(bpy.data.objects[mapping[n]]),d['horse_display_'+str(j)][i]) for j,n in enumerate(names))
        assert max(errors.values())<2e-5,(ident,f,errors);audit.append(errors)
        samples.append({'basis':np.array([b.matrix_basis for b in r.pose.bones]),'horse_basis':np.array([b.matrix_basis for b in h.pose.bones]),'posed':np.array([b.matrix for b in r.pose.bones]),'world':np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])})
        for ob in [r,h]:
            a.key(ob,float(f),previous)
            for b in ob.pose.bones:a.key(b,float(f),previous)
        if i%16==0:print('## adopted complete galloping phase',ident,float(f),flush=True)
    for ob in [r,h]:
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.modifiers.new('CYCLES')
    seam={k:a.err(samples[0][k],samples[-1][k]) for k in samples[0]};assert max(seam.values())<2e-5
    bb=np.array(bounds);assert len(bb)>100 and np.isfinite(bb).all();p['complete_equipped_bounds']=[bb.min(0).tolist(),bb.max(0).tolist()]
    checks[ident]={'samples':65,'maximum_source_errors':{k:max(x.get(k,0) for x in audit) for k in audit[0]},'seam_errors':seam,'contacts':contacts,'wrist_carry_fit':carry_fit};expected[ident]=samples;presets[ident]=p
presets={style+'_'+k+'_gallop':presets[style+'_'+k+'_gallop'] for k in ['saber','lance']}
protected=a.verify_protected(before);activate(presets[style+'_saber_gallop']);bpy.context.scene['Mameluke_R110_presets']=json.dumps(presets);bpy.context.scene['Mameluke_R110_review']='pending'
path=O/('Mameluke_R110_'+style.title()+'_Full_Speed_Riding.blend');assert not path.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);digest=sha(path)
bpy.ops.wm.open_mainfile(filepath=str(path));a.verify_protected(before)
for ident,p in presets.items():
    activate(p);r=bpy.data.objects[a.ACTOR];h=bpy.data.objects[a.HORSE];maxima={k:0 for k in ['basis','horse_basis','posed','world']}
    for i,f in enumerate(cache[p['loadout']]['phases']):
        a.frame(float(f));limits(r);now={'basis':[b.matrix_basis for b in r.pose.bones],'horse_basis':[b.matrix_basis for b in h.pose.bones],'posed':[b.matrix for b in r.pose.bones],'world':[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]}
        for k in maxima:maxima[k]=max(maxima[k],a.err(now[k],expected[ident][i][k]))
    assert max(maxima.values())<2e-5,(ident,maxima);checks[ident]['saved_reopened_errors']=maxima
    print('## reopened complete galloping action',ident,maxima,flush=True)
after=old.binding_state();allowed=set(hidden)|{a.SWORD,a.SHIELD,LANCE}|({cuff_pair['original']} if cuff_pair else set());assert {k:v for k,v in after.items() if k in bindings and k not in allowed}=={k:v for k,v in bindings.items() if k not in allowed}
write(style+'_scene_receipt.json',{'scene':str(path),'scene_sha256':digest,'appearance':z,'sources':{k:{q:v[q] for q in ['scene','sha256','cache_sha256']} for k,v in cap.items()},'neutral_reference':neutral,'presets':presets,'checks':checks,'protected':protected,'galloping_palette':palette,'display_mapping':mapping,'hidden_originals':hidden,'scope':'Original complete0.8s R76/R84 horse gait and absolute neutral-relative balanced torso/neck deltas; current fitted left arm/original fists, source native right carry and canonical palm mounts.26 exact animated horse/armor/tack surfaces, current palette-role materials.65 source/saved half phases and9 cuff/equipped/horse-geometry samples per action. Known covered forearm/lining, underarm and original rear seam remain OPEN. Not continuous/all-body clearance, full variants, export or game.','author_review':'pending','installed':False})
print('## complete full-speed native',style,digest,flush=True)
