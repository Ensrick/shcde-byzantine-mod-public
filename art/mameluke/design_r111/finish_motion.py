"""Finish only the measured recovery fit, then verify/reopen complete banks."""
from pathlib import Path
import ast,sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from mathutils import Quaternion
style=sys.argv[sys.argv.index('--')+1];cuff_receipt=read('design_r111/'+style+'_articulated_cuff_receipt.json')
assert sha(cuff_receipt['scene'])==cuff_receipt['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=cuff_receipt['scene'])
presets=json.loads(bpy.context.scene['Mameluke_R111_presets']);activate(next(iter(presets.values())));r=bpy.data.objects[a.ACTOR]
before=a.snapshot();before['constraints'].pop(a.ACTOR) # The separate action rig selects exact frozen source profiles per action. Original rig stays protected.
reference={}
for ident,p in presets.items():
    activate(p);values=[]
    for f in np.arange(1,p['end']+.01,.5):
        a.frame(float(f));values.append(np.array([b.matrix_basis for b in r.pose.bones]))
    reference[ident]=np.array(values)
layer=None
if style=='scale':
    # Reuse the explicit bounded whole-chain operation; never execute the old
    # radial-fitting script's startup, rejected grid, source loader or save.
    source=H/'fit.py';text=source.read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.If) and ast.get_source_segment(text,n.test)=="style=='scale'")
    exec(compile(ast.get_source_segment(text,node),str(source)+'::recovery_layer_only','exec'),globals())
checks={};failures=[];expected={}
for ident,p in presets.items():
    activate(p);rows=[];samples=[];maximum_preserved=0;baseline=reference[ident];names=list(r.pose.bones.keys())
    allowed={'clavicle_r'} if style=='scale' and p['stroke']=='lance_medium' else set()
    for i,f in enumerate(np.arange(1,p['end']+.01,.5)):
        a.frame(float(f));limits(r);basis=np.array([b.matrix_basis for b in r.pose.bones])
        preserved=max(a.err(basis[j],baseline[i,j]) for j,n in enumerate(names) if n not in allowed);maximum_preserved=max(maximum_preserved,preserved);assert preserved<2e-5
        if (f-1)%5==0 or f==p['end']:
            cuff=old.cuff_contacts(cuff_scope(p));weapon=old.weapon_contacts(p['loadout']);row={'frame':float(f),'cuff':cuff,'weapon':weapon};rows.append(row)
            if cuff[metal(p)]['exposed_hand_crossings'] or weapon['unintended_crossings'] or weapon['weapon_floor_m']<=-.002:failures.append({'id':ident,**row})
        samples.append({'basis':basis,'posed':np.array([b.matrix for b in r.pose.bones]),'horse_basis':np.array([b.matrix_basis for b in bpy.data.objects[a.HORSE].pose.bones]),'world':np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])})
    seam={k:a.err(samples[0][k],samples[-1][k]) for k in samples[0]};assert max(seam.values())<2e-5
    checks[ident]={'samples':len(samples),'contacts':rows,'source_replay_preserved_basis_error':maximum_preserved,'allowed_source_fit_channels':list(allowed),'seam_errors':seam};expected[ident]=samples
    print('## final complete melee gate',ident,'failures',len(failures),flush=True)
activate(next(iter(presets.values())));protected=a.verify_protected(before)
bpy.context.scene['Mameluke_R111_presets']=json.dumps(presets)
path=O/('Mameluke_R111_'+style.title()+'_Melee'+('_FAILED_RECOVERY_FIT' if failures else '')+'.blend');assert not path.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);digest=sha(path)
bpy.ops.wm.open_mainfile(filepath=str(path));a.verify_protected(before)
for ident,p in presets.items():
    activate(p);r=bpy.data.objects[a.ACTOR];maxima={k:0 for k in ['basis','posed','horse_basis','world']}
    for i,f in enumerate(np.arange(1,p['end']+.01,.5)):
        a.frame(float(f));limits(r)
        now={'basis':[b.matrix_basis for b in r.pose.bones],'posed':[b.matrix for b in r.pose.bones],'horse_basis':[b.matrix_basis for b in bpy.data.objects[a.HORSE].pose.bones],'world':[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]}
        for k in maxima:maxima[k]=max(maxima[k],a.err(now[k],expected[ident][i][k]))
    assert max(maxima.values())<2e-5;checks[ident]['saved_reopened_errors']=maxima
    print('## final saved native melee replay',ident,maxima,flush=True)
write(style+'_scene_receipt'+('_FAILED_RECOVERY_FIT' if failures else '')+'.json',{'scene':str(path),'scene_sha256':digest,'appearance':BANKS[style],'sources':SOURCES,'presets':presets,'checks':checks,'protected':protected,'failed_fit_samples':failures,'articulated_cuff_receipt':style+'_articulated_cuff_receipt.json','actual_cuff_radial_clearance_m':cuff_receipt['selected_trial']['radial_clearance_m'],'optional_source_recovery_layer':layer,'scope':'Complete original attacks/recoveries and clocks on both approved current outfits. Separate source-profile action rig, pose-preserving distal cuff skinning plus4mm local relief; hands/fingers unchanged. Scale medium lance has bounded whole-chain clavicle recovery fit only. Original actors, original failed/source actions and artwork retained. Full saved integer/half-frame replay and limits; actual cuff/weapon checks every5 native frames. Sampled, not continuous contact certification.','author_review':'pending','installed':False})
assert not failures,('Final equipped gate failed; preserved native and receipt',len(failures))
