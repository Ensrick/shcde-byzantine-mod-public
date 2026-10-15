"""Read-only exact base-bind compatibility for the next native downward source."""
from pathlib import Path
import bpy,sys,json
import numpy as np
H=Path(__file__).resolve().parent;R=H.parents[4];sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
inputs=n.read(H.parent/'inputs.json');base=next(x for x in inputs['actions'] if x['action']=='medium_lance');target=next(x for x in inputs['actions'] if x['action']=='downward_lance');approval=n.read(H.parent/'clasp_seating/author_approval.json')
def describe(item):
 path=R/item['scene'];assert n.sha(path)==item.get('sha256',item.get('scene_sha256'));bpy.ops.wm.open_mainfile(filepath=str(path));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];parts={}
 for role in ['Torso','boots']:
  ob=next(o for o in bpy.context.scene.objects if not o.hide_render and o.name.endswith('Full_Original_'+role));names={g.index:g.name for g in ob.vertex_groups};weights=[{names[g.group]:g.weight for g in v.groups if names[g.group] in rig.data.bones} for v in ob.data.vertices];used=sorted({k for w in weights for k in w})
  parts[role]={'object':ob.name,'coords':np.array([v.co[:] for v in ob.data.vertices],np.float32),'weights':weights,'topology_UV_material_indices':n.c.digest({'edges':[e.vertices[:] for e in ob.data.edges],'faces':[p.vertices[:] for p in ob.data.polygons],'uv':{l.name:[v.uv[:] for v in l.data] for l in ob.data.uv_layers},'mat':[p.material_index for p in ob.data.polygons]}),'rest':n.c.digest({k:n.c.matrix(rig.data.bones[k].matrix_local) for k in used}),'deform_bind':n.c.digest(n.c.matrix(rig.matrix_world.inverted()@ob.matrix_world)),'armature_modifiers':[(m.type,getattr(m,'use_deform_preserve_volume',False)) for m in ob.modifiers if m.type=='ARMATURE']}
 hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];return parts,n.c.digest([v.co[:] for v in hand.data.vertices])
ref,hand=describe(base);to,targethand=describe(target);corrected,_=describe(approval);rows={}
for role in ref:
 a,b=ref[role],to[role];fields=['topology_UV_material_indices','rest','deform_bind','armature_modifiers'];checks={k:a[k]==b[k] for k in fields};checks['all_actual_deform_weights']=a['weights']==b['weights'];checks['all_original_raw_coordinates']=np.array_equal(a['coords'],b['coords']);changed=np.flatnonzero(np.any(a['coords']!=corrected[role]['coords'],axis=1));weight_ids=[i for i in range(len(a['weights'])) if a['weights'][i]!=corrected[role]['weights'][i]]
 rows[role]={'source_object':a['object'],'target_object':b['object'],'base_compatibility':checks,'approved_coordinate_delta_vertices':changed.tolist(),'approved_weight_delta_vertices':weight_ids,'safe_exact_bind_transfer':all(checks.values())}
out={'status':'READ-ONLY exact source compatibility; not an edited or visually approved downward candidate','forward_original':base,'downward_original':target,'approved_forward':{'scene':approval['scene'],'sha256':approval['scene_sha256']},'parts':rows,'original_fists_match':hand==targethand,'compatible':hand==targethand and all(x['safe_exact_bind_transfer'] for x in rows.values()),'native_sources_unchanged':all(n.sha(R/x['scene'])==x.get('sha256',x.get('scene_sha256')) for x in [base,target,approval])}
(H/'preflight.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print('## Downward exact source preflight',out['compatible'],json.dumps({k:v['base_compatibility'] for k,v in rows.items()}),flush=True)
