"""Restore the existing guard's missing forearm-twist skin on an outfit copy.

No new motion: preserve the approved source actions and exact reference surface.
"""
from pathlib import Path
import ast,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
src=read('design_r111/scale_articulated_cuff_receipt.json');assert sha(src['scene'])==src['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=src['scene'])
presets=json.loads(bpy.context.scene['Mameluke_R111_presets']);first=presets['scale_saber_downward'];activate(first);a.frame(1);r=bpy.data.objects[a.ACTOR]
before=a.snapshot();before['constraints'].pop(a.ACTOR)
original=bpy.data.objects[a.TORSO];original_geometry=a.g.geo(original);original_surface=a.surface(original)
ob=original.copy();ob.data=original.data.copy();ob.name='Mameluke_R111_Scale_Torso_Native_Forearm_Twist';bpy.context.scene.collection.objects.link(ob);original.hide_render=True;ob.hide_render=False
assert len(ob.modifiers)==1 and ob.modifiers[0].type=='ARMATURE'
raw=np.array([v.co[:] for v in ob.data.vertices],np.float32);assert len(raw)==len(original_surface)
text=(H.parent/'design_r100/fit_cuff.py').read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='skin_world_matrix');env={'np':np,'bpy':bpy};exec(compile(ast.get_source_segment(text,node),'native_forearm_skin_inverse','exec'),env);skin=env['skin_world_matrix']
lower=ob.vertex_groups['lowerarm_r'];twist=ob.vertex_groups.get(CTRL[2]) or ob.vertex_groups.new(name=CTRL[2]);assert r.data.bones[CTRL[2]].use_deform
elbow=np.array((r.matrix_world@r.pose.bones['lowerarm_r'].matrix).translation);wrist=np.array((r.matrix_world@r.pose.bones['hand_r'].matrix).translation);direction=wrist-elbow;length=np.linalg.norm(direction);direction/=length
changes=[]
for v in ob.data.vertices:
    weight=next((q.weight for q in v.groups if q.group==lower.index),0)
    if weight<=1e-7:continue
    i=v.index;point=original_surface[i];station=float((point-elbow)@direction/length);t=float(np.clip((station-.25)/.55,0,1));blend=t*t*(3-2*t)
    if blend<=0:continue
    old_twist=next((q.weight for q in v.groups if q.group==twist.index),0)
    before_skin=skin(ob,v);assert np.max(np.abs((before_skin@np.r_[raw[i],1])[:3]-point))<2e-6
    lower.add([i],weight*(1-blend),'REPLACE');twist.add([i],old_twist+weight*blend,'REPLACE')
    new=skin(ob,v);v.co=(np.linalg.inv(new)@np.r_[point,1])[:3]
    changes.append({'id':i,'forearm_station_fraction':station,'twist_blend':blend,'old_lowerarm_weight':weight,'new_lowerarm_weight':weight*(1-blend),'old_twist_weight':old_twist,'new_twist_weight':old_twist+weight*blend})
ob.data.update();bpy.context.view_layer.update();reference_error=a.err(a.surface(ob),original_surface);assert reference_error<2e-6
contact_ids=set(read('design_r111/scale_recovery_region_probe.json')['contacted_original_vertex_ids'])
required_contact_ids={i for i in contact_ids if any(q.group==original.vertex_groups['lowerarm_r'].index and q.weight>1e-7 for q in original.data.vertices[i].groups)}
assert required_contact_ids and required_contact_ids<=set(z['id'] for z in changes),'Every actually contacted lowerarm-weighted vertex must gain the missing twist; already hand-bound vertices remain unchanged.'
assert a.g.geo(original)==original_geometry
for p in presets.values():p['combat_lining']={'original':original.name,'derived':ob.name}
def scope(p):
    return cuff_scope(p)
write('scale_forearm_skin_delta.json',{'source':src['scene_sha256'],'original':original.name,'derived':ob.name,'original_geometry_sha256':original_geometry,'original_guard_skin_records':first['source_guard_profile']['skin'],'weight_changes':changes,'original_positions':raw[[z['id'] for z in changes]].tolist(),'fitted_positions':[list(ob.data.vertices[z['id']].co) for z in changes],'reference_complete_surface_error_m':reference_error,'actual_old_contact_vertex_ids':sorted(contact_ids),'all_actual_contact_vertices_in_corrected_skin':True,'operation':'Existing guard.install forearm rule: transfer lowerarm_r weight to native Twist, smooth25–80% elbow-to-wrist station. Preserve exact posed reference shape by actual linear-skin inverse on a separate outfit copy. Original outfit arrived after guard installation and its contacted forearm has no native Twist influence. Original actor, old mesh/weights and all motion curves retained.'})
checks={};expected={};failures=[]
for ident,p in presets.items():
    activate(p);rows=[];samples=[]
    for f in np.arange(1,p['end']+.01,.5):
        a.frame(float(f));limits(r)
        if (f-1)%5==0 or f==p['end'] or (p['stroke']=='lance_medium' and f>=71):
            c=old.cuff_contacts(scope(p));w=old.weapon_contacts(p['loadout']);row={'frame':float(f),'cuff':c,'weapon':w};rows.append(row)
            if c[metal(p)]['exposed_hand_crossings'] or w['unintended_crossings'] or w['weapon_floor_m']<=-.002:failures.append({'id':ident,**row})
        samples.append({'basis':np.array([b.matrix_basis for b in r.pose.bones]),'posed':np.array([b.matrix for b in r.pose.bones]),'horse_basis':np.array([b.matrix_basis for b in bpy.data.objects[a.HORSE].pose.bones]),'world':np.array([bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]])})
    seam={k:a.err(samples[0][k],samples[-1][k]) for k in samples[0]};assert max(seam.values())<2e-5
    checks[ident]={'samples':len(samples),'contacts':rows,'seam_errors':seam};expected[ident]=samples;print('## source-motion native forearm-skin gate',ident,'failures',len(failures),flush=True)
activate(first);protected=a.verify_protected(before);bpy.context.scene['Mameluke_R111_presets']=json.dumps(presets)
path=O/('Mameluke_R111_Scale_Melee'+('_FAILED_FOREARM_SKIN' if failures else '')+'.blend');assert not path.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True);digest=sha(path)
bpy.ops.wm.open_mainfile(filepath=str(path));a.verify_protected(before)
for ident,p in presets.items():
    activate(p);r=bpy.data.objects[a.ACTOR];maxima={k:0 for k in ['basis','posed','horse_basis','world']}
    for i,f in enumerate(np.arange(1,p['end']+.01,.5)):
        a.frame(float(f));limits(r);now={'basis':[b.matrix_basis for b in r.pose.bones],'posed':[b.matrix for b in r.pose.bones],'horse_basis':[b.matrix_basis for b in bpy.data.objects[a.HORSE].pose.bones],'world':[bpy.data.objects[n].matrix_world for n in [a.ACTOR,a.HORSE,a.SWORD,a.SHIELD,LANCE]]}
        for k in maxima:maxima[k]=max(maxima[k],a.err(now[k],expected[ident][i][k]))
    assert max(maxima.values())<2e-5;checks[ident]['saved_reopened_errors']=maxima;print('## saved native source-motion skin fit',ident,maxima,flush=True)
write('scale_scene_receipt'+('_FAILED_FOREARM_SKIN' if failures else '')+'.json',{'scene':str(path),'scene_sha256':digest,'appearance':BANKS['scale'],'sources':SOURCES,'presets':presets,'checks':checks,'protected':protected,'failed_fit_samples':failures,'articulated_cuff_receipt':'scale_articulated_cuff_receipt.json','forearm_skin_delta':'scale_forearm_skin_delta.json','actual_cuff_radial_clearance_m':.004,'source_motion_changed':False,'optional_source_recovery_layer':None,'scope':'Original complete source motions and clocks unchanged. Exact source-profile action rig; copied cuffs with native wrist skin and4mm clearance. Scale forearm lining copy gains original guard Twist skin, preserving reference surface below2micrometres. Original meshes/weights/fingers/materials/actions/rigs retained. Full actual saved half-frame replay; cuff/weapon samples every5 frames, plus complete half-frame medium-lance recovery.','author_review':'pending','installed':False})
assert not failures,('Native forearm skin fit failed; preserve actual report/native',len(failures))
