from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
cap=read('design_r109/capture_receipt.json');cache={}
for k,z in cap.items():
    assert sha(z['cache'])==z['cache_sha256']
    with np.load(z['cache']) as d:cache[k]={n:d[n] for n in d.files}
d=cache['walk'];l=cache['lance'];rest=cache['relaxed'];phases=d['phases'];assert len(phases)==65
style=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'scale';assert style in BANKS
z=BANKS[style];assert sha(z['scene'])==z['sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene'])
original_presets=json.loads(bpy.context.scene['Mameluke_R108_presets'])
initial=original_presets[style+'_saber_relaxed'] if style=='scale' else original_presets[style+'_lance_relaxed']
old.activate(initial);a.frame(1)
r=bpy.data.objects[a.ACTOR];h=bpy.data.objects[a.HORSE]
before=a.snapshot();bindings=old.binding_state();rig0=r.matrix_world.copy();currentbase={b.name:b.matrix_basis.copy() for b in r.pose.bones}
for n,v in cap['walk']['rest'].items():assert a.g.rest(r).get(n)==v,('Actual rest mismatch',n)
assert a.g.rest(h)==cap['walk']['horse_rest']
for n in CTRL+['upperarm_r','lowerarm_r','hand_r']:assert cap['lance']['rest'][n]==a.g.rest(r)[n]
# R108 and R104 share the exact current fitted actor: keep their approved limbs,
# not the old left-arm hierarchy in R82. Restore original R104 saber carry only.
base={n:m.copy() for n,m in currentbase.items()}
for n in CTRL:base[n]=Matrix(rest['basis'][0,list(rest['names']).index(n)])
for n in CTRL:
    j=list(l['names']).index(n);assert np.max(np.abs(l['basis'][:,j]-l['basis'][0,j]))<2e-5,('Moving lance control requires full adaptation',n)
for ac in bpy.data.actions:ac.use_fake_user=True
# Actual approved walking garment/underlap objects, with current palette roles.
display,hidden=a.fitted_walk()
for src,name in list(display.items()):
    ob=bpy.data.objects[name];ob.name=name.replace('R99','R109');display[src]=ob.name
palette_pairs=[('Rear','Cataphract_R7_Hind_Quarter_Armor'),('Rear_Trim','Cataphract_R10_Hind_Leather_Hem'),('Front','Cataphract_R6_Front_Quarter_Armor'),('Front_Trim','Cataphract_R15_Split_Front_Leather_Hem'),('Saddle_Underlap','Mameluke_R56_Saddle_Rear_Coverage_Underlap')]
palette={}
for suffix,original in palette_pairs:
    ob=bpy.data.objects['Mameluke_R109_Walk_'+suffix];matl=bpy.data.objects[original].material_slots[0].material
    assert ob.material_slots[0].material==matl;palette[ob.name]={'role':original,'material':matl.name,'hash':a.c.material_hash(matl)}
presets={};expected={};checks={}
for loadout in ['saber','lance']:
    ident=style+'_'+loadout+'_walk'
    for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]:
        ob=bpy.data.objects[n];ob.animation_data_create();ob.animation_data.action=None
    a.frame(1)
    p={'id':ident,'style':style,'loadout':loadout,'end':33,'fps':40,'duration_seconds':0.8,'actions':{},'mounts':{},'walking_display':display}
    for n,bo in [(a.SWORD,'hand_r' if loadout=='saber' else 'pelvis'),(a.SHIELD,'lowerarm_l'),(LANCE,'hand_r')]:
        p['mounts'][n]=cap['relaxed']['mounts'][n] if loadout=='saber' and n in [a.SWORD,a.SHIELD] else original_presets[style+'_lance_relaxed']['mounts'][n] if n in [a.SWORD,LANCE] else cap['relaxed']['mounts'][n]
    if loadout=='lance':
        for n in CTRL:base[n]=Matrix(l['basis'][0,list(l['names']).index(n)])
    else:
        for n in CTRL:base[n]=Matrix(rest['basis'][0,list(rest['names']).index(n)])
    for ob in [r,h]:
        ac=bpy.data.actions.new('R109_'+ident+'_'+ob.name);ac.use_fake_user=True;ob.animation_data.action=ac;p['actions'][ob.name]=ac.name
    for n in [a.SWORD,a.SHIELD,LANCE]:p['actions'][n]=None
    activate(p);previous={};samples=[];audit=[];scope=old.cuff_scope(style);contacts=[]
    for i,f in enumerate(phases):
        a.frame(float(f));h.matrix_world=Matrix(d['horse_world'][i])
        for b,m in zip(h.pose.bones,d['horse_basis'][i]):b.matrix_basis=Matrix(m)
        for n,m in base.items():r.pose.bones[n].matrix_basis=m
        for n in CHAIN:
            j=list(d['names']).index(n);q=Matrix(d['basis'][i,j]).to_quaternion()@Matrix(d['basis'][0,j]).to_quaternion().inverted()
            loc,rot,scale=base[n].decompose();r.pose.bones[n].matrix_basis=Matrix.LocRotScale(loc,q@rot,scale)
        r.matrix_world=Matrix(d['seat'][i])@Matrix(d['seat'][0]).inverted()@rig0;bpy.context.view_layer.update();limits(r)
        errors={'unchanged_limbs_fingers':max(a.err(r.pose.bones[n].matrix_basis,m) for n,m in base.items() if n not in CHAIN),'native_horse_basis':a.err([b.matrix_basis for b in h.pose.bones],d['horse_basis'][i]),'horse_surface':a.err(a.surface(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']),d['horse_surface'][i]),'seat_relation':a.err((h.matrix_world@h.pose.bones['Torso2'].matrix).inverted()@r.matrix_world,Matrix(d['seat'][0]).inverted()@rig0)}
        for n,bo in [(a.SWORD,'hand_r' if loadout=='saber' else 'pelvis'),(a.SHIELD,'lowerarm_l'),(LANCE,'hand_r')]:errors[n+'_mount']=a.err((r.matrix_world@r.pose.bones[bo].matrix).inverted()@bpy.data.objects[n].matrix_world,p['mounts'][n])
        assert max(errors.values())<2e-5,(ident,f,errors);audit.append(errors)
        if i%8==0:
            c=old.cuff_contacts(scope);metal='Mameluke_R88_Cataphract_R83_Full_Original_boots' if style=='scale' else 'Mameluke_R102_Lamellar_Cataphract_Varangian_Bracers_Greaves_Boo'
            assert c[metal]['exposed_hand_crossings']==0,(ident,f,'Exposed hand metal',c)
            weapon=old.weapon_contacts(loadout);assert not weapon['unintended_crossings'] and weapon['weapon_floor_m']>-.002,(ident,f,weapon)
            contacts.append({'frame':float(f),'cuff':c,'weapon':weapon})
        samples.append({'basis':np.array([b.matrix_basis for b in r.pose.bones]),'horse_basis':np.array([b.matrix_basis for b in h.pose.bones]),'posed':np.array([b.matrix for b in r.pose.bones]),'world':np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])})
        for ob in [r,h]:
            a.key(ob,float(f),previous)
            for b in ob.pose.bones:a.key(b,float(f),previous)
        if i%16==0:print('## adopted walking phase',ident,float(f),flush=True)
    for ob in [r,h]:
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.modifiers.new('CYCLES')
    seams={k:a.err(samples[0][k],samples[-1][k]) for k in samples[0]};assert max(seams.values())<2e-5,seams
    expected[ident]=samples;presets[ident]=p;checks[ident]={'samples':65,'maximum_source_errors':{k:max(x[k] for x in audit) for k in audit[0]},'seam_errors':seams,'contacts':contacts,'native_carry_controls':{n:mat(base[n]) for n in CTRL}}
protected=a.verify_protected(before);activate(presets[style+'_saber_walk']);bpy.context.scene['Mameluke_R109_presets']=json.dumps(presets);bpy.context.scene['Mameluke_R109_review']='pending'
path=O/('Mameluke_R109_'+style.title()+'_Slow_Riding.blend');assert not path.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);digest=sha(path)
bpy.ops.wm.open_mainfile(filepath=str(path));a.verify_protected(before)
for ident,p in presets.items():
    activate(p);r=bpy.data.objects[a.ACTOR];h=bpy.data.objects[a.HORSE];maxima={k:0 for k in ['basis','horse_basis','posed','world']}
    for i,f in enumerate(phases):
        a.frame(float(f));limits(r)
        now={'basis':[b.matrix_basis for b in r.pose.bones],'horse_basis':[b.matrix_basis for b in h.pose.bones],'posed':[b.matrix for b in r.pose.bones],'world':[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]}
        for k in maxima:maxima[k]=max(maxima[k],a.err(now[k],expected[ident][i][k]))
    assert max(maxima.values())<2e-5,(ident,maxima);checks[ident]['saved_reopened_errors']=maxima
    print('## reopened complete slow ride',ident,maxima,flush=True)
after=old.binding_state();allowed={a.SWORD,a.SHIELD,LANCE}|set(hidden)
assert {k:v for k,v in after.items() if k in bindings and k not in allowed}=={k:v for k,v in bindings.items() if k not in allowed}
write(style+'_scene_receipt.json',{'scene':str(path),'scene_sha256':digest,'appearance':z,'sources':{k:{q:v[q] for q in ['scene','sha256','cache_sha256']} for k,v in cap.items()},'presets':presets,'checks':checks,'protected':protected,'walking_palette':palette,'display_mapping':display,'hidden_originals':hidden,'scope':'Complete original 0.8s walking cycle, current approved fitted arms/fists with original source spine deltas and horse-seat relation. Lance carries R82 original constant controls. Nine actual cuff/weapon checks per clip,65 half-frame source and saved replay checks. Original covered forearm/lining and underarm contacts remain OPEN; no all-body continuous clearance claim.','author_review':'pending','installed':False})
print('## native complete',style,digest,flush=True)
