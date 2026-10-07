"""Inspect the approved R37 body and current equipment; no scene mutations saved."""
import bpy,json,hashlib,os
from pathlib import Path
HERE=Path(__file__).resolve().parent;AR=HERE.parent
c=json.loads((AR/'CURRENT_REVIEW.json').read_text())
old=c['relaxed_idle_review'];old_path=AR/old['scene']
current=json.loads((AR/'javelin_sprint_r102/manifest.json').read_text())
out={}
for key,path,sha,rig_name,action in (
    ('r37',old_path,old['sha256'],'Shared_Humanoid_CC0_Rig',old['action']),
    ('current',Path(current['scene']),current['sha256'],current['rig'],current['action'])):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
    bpy.ops.wm.open_mainfile(filepath=str(path));rig=bpy.data.objects[rig_name]
    assert rig.animation_data.action.name==action
    row={'scene':str(path.relative_to(HERE.parents[3])) if key=='r37' else str(path),'sha256':sha,'rig':rig_name,'action':action,'bones':{b.name:{'parent':b.parent.name if b.parent else None,'rest':[list(r) for r in b.matrix_local]} for b in rig.data.bones},'constraints':{p.name:[(x.name,x.type,x.influence,x.mute) for x in p.constraints] for p in rig.pose.bones},'fingers':{},'props':{},'action_range':list(rig.animation_data.action.frame_range)}
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    for p in rig.pose.bones:
        if p.name.startswith(('thumb_','index_','middle_','ring_','pinky_')):row['fingers'][p.name]=list(p.rotation_quaternion)
    for name in ('Vanguard_Kite_Shield','Vanguard_Sword','Vanguard_Javelin_Throw'):
        o=bpy.data.objects[name];side='l' if name=='Vanguard_Kite_Shield' else 'r';hand=rig.matrix_world@rig.pose.bones['hand_'+side].matrix
        row['props'][name]={'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'hand_relative':[list(r) for r in hand.inverted()@o.matrix_world],'visible':not o.hide_render}
    out[key]=row
common=set(out['r37']['bones'])&set(out['current']['bones'])
out['comparison']={'common_bones':len(common),'source_only':sorted(set(out['r37']['bones'])-common),'current_only':sorted(set(out['current']['bones'])-common),'rest_error':max(abs(x-y) for n in common for a,b in zip(out['r37']['bones'][n]['rest'],out['current']['bones'][n]['rest']) for x,y in zip(a,b)),'parent_mismatches':[n for n in common if out['r37']['bones'][n]['parent']!=out['current']['bones'][n]['parent']],'finger_component_error':max(abs(x-y) for n,qs in out['r37']['fingers'].items() for x,y in zip(qs,out['current']['fingers'][n]))}
(HERE/'probe.json').write_text(json.dumps(out,indent=2)+'\n')
print('## R103 idle source inventory',json.dumps(out['comparison']),flush=True)
