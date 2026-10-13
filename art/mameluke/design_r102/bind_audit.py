"""Reopened donor/recipient audit of every actual weighted deform bone."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));A=S['approved_lamellar_source'];assert c.a.g.sha(A['scene'])==A['sha256'];bpy.ops.wm.open_mainfile(filepath=A['scene']);c.a.frame(1);donors={}
for row in S['lamellar_body']:
 ob=bpy.data.objects[row['source_object']];rig=next(m for m in ob.modifiers if m.type=='ARMATURE').object;group={g.index:g.name for g in ob.vertex_groups};weighted={group[w.group] for v in ob.data.vertices for w in v.groups if w.weight>0 and group[w.group] in rig.data.bones and rig.data.bones[group[w.group]].use_deform};assert weighted
 donors[row['source_object']]={'weighted':{n:np.array(rig.data.bones[n].matrix_local) for n in weighted},'bind':np.array(rig.matrix_world.inverted()@ob.matrix_world)}
bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1);target=bpy.data.objects[c.a.ACTOR];rows=[]
for row in S['lamellar_body']:
 ob=bpy.data.objects[row['object']];donor=donors[row['source_object']];assert set(donor['weighted']).issubset(set(target.data.bones.keys()));error=max(c.a.err(target.data.bones[n].matrix_local,value) for n,value in donor['weighted'].items());binderror=c.a.err(target.matrix_world.inverted()@ob.matrix_world,donor['bind']);assert error<2e-6 and binderror<2e-6;rows.append({'object':ob.name,'actual_weighted_deform_bones':len(donor['weighted']),'missing_deform_bones':0,'max_rest_error':error,'object_to_rig_bind_error':binderror})
(H/'bind_audit.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'checks':rows,'reviewer':'Sol self-audit; no independent reviewer','scope':'Actual skin binding compatibility, not a visual contact or animation quality verdict.'},indent=2),encoding='utf-8');print('## Full weighted bind audit',rows,flush=True)
