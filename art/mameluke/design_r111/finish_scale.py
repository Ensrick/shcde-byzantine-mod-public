"""Complete scale bank from verified cuff checkpoint and native-mode recovery fit."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
import wrist_recovery as recovery_layer
style='scale';cuff=read('design_r111/scale_articulated_cuff_receipt.json');assert sha(cuff['scene'])==cuff['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=cuff['scene'])
presets=json.loads(bpy.context.scene['Mameluke_R111_presets']);activate(next(iter(presets.values())));r=bpy.data.objects[a.ACTOR];before=a.snapshot();before['constraints'].pop(a.ACTOR)
layer=recovery_layer.fit(presets['scale_lance_medium']);checks={};expected={};failures=[]
for ident,p in presets.items():
    activate(p);rows=[];samples=[];source_error=0;names=list(r.pose.bones.keys())
    for i,f in enumerate(np.arange(1,p['end']+.01,.5)):
        a.frame(float(f));limits(r);basis=np.array([b.matrix_basis for b in r.pose.bones])
        if p['stroke']=='lance_medium':
            e=max(a.err(basis[j],layer['source_basis'][i,j]) for j,n in enumerate(names) if n not in layer['changed_bones']);source_error=max(source_error,e);assert e<2e-5
        if (f-1)%5==0 or f==p['end']:
            c=old.cuff_contacts(cuff_scope(p));w=old.weapon_contacts(p['loadout']);row={'frame':float(f),'cuff':c,'weapon':w};rows.append(row)
            if c[metal(p)]['exposed_hand_crossings'] or w['unintended_crossings'] or w['weapon_floor_m']<=-.002:failures.append({'id':ident,**row})
        samples.append({'basis':basis,'posed':np.array([b.matrix for b in r.pose.bones]),'horse_basis':np.array([b.matrix_basis for b in bpy.data.objects[a.HORSE].pose.bones]),'world':np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])})
    seam={k:a.err(samples[0][k],samples[-1][k]) for k in samples[0]};assert max(seam.values())<2e-5
    checks[ident]={'samples':len(samples),'contacts':rows,'source_other_basis_error':source_error,'seam_errors':seam};expected[ident]=samples;print('## scale final complete melee',ident,'failures',len(failures),flush=True)
activate(next(iter(presets.values())));protected=a.verify_protected(before);bpy.context.scene['Mameluke_R111_presets']=json.dumps(presets)
path=O/('Mameluke_R111_Scale_Melee'+('_FAILED_RECOVERY_FIT' if failures else '')+'.blend');assert not path.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);digest=sha(path)
bpy.ops.wm.open_mainfile(filepath=str(path));a.verify_protected(before)
for ident,p in presets.items():
    activate(p);r=bpy.data.objects[a.ACTOR];maxima={k:0 for k in ['basis','posed','horse_basis','world']}
    for i,f in enumerate(np.arange(1,p['end']+.01,.5)):
        a.frame(float(f));limits(r)
        now={'basis':[b.matrix_basis for b in r.pose.bones],'posed':[b.matrix for b in r.pose.bones],'horse_basis':[b.matrix_basis for b in bpy.data.objects[a.HORSE].pose.bones],'world':[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]}
        for k in maxima:maxima[k]=max(maxima[k],a.err(now[k],expected[ident][i][k]))
    assert max(maxima.values())<2e-5;checks[ident]['saved_reopened_errors']=maxima;print('## scale final saved melee',ident,maxima,flush=True)
write('scale_scene_receipt'+('_FAILED_RECOVERY_FIT' if failures else '')+'.json',{'scene':str(path),'scene_sha256':digest,'appearance':BANKS['scale'],'sources':SOURCES,'presets':presets,'checks':checks,'protected':protected,'failed_fit_samples':failures,'articulated_cuff_receipt':'scale_articulated_cuff_receipt.json','actual_cuff_radial_clearance_m':cuff['selected_trial']['radial_clearance_m'],'optional_source_recovery_layer':{k:v for k,v in layer.items() if k!='source_basis'},'scope':'Complete original attacks/recoveries/clocks. Separate exact-source-profile rig; pose-preserving cuff skinning and4mm local relief. Scale medium lance only: bounded whole-arm recovery layer. Original artwork, fingers, native controls/profiles, other source actions preserved. Actual save/reopen full half-frame replay; cuff/weapon geometry every5 native frames.','author_review':'pending','installed':False})
assert not failures,('Equipped scale bank failed; retained',len(failures))
