"""Read-only R43 equipped-guard intake; no model or animation mutation."""
from pathlib import Path
HELPERS=Path(__file__).parents[1]/'model_edits/hammered_helmet_r37.py'
exec(compile(HELPERS.read_text().split("if MODE=='build':")[0],str(HELPERS),'exec'))
OUT=ART/'lord/animation_review/guard_r1';OUT.mkdir(exist_ok=True)
report={'scene_sha256':sha(bpy.data.filepath),'action':rig.animation_data.action.name,'parts':{},'bones':{}}
for name in ['Lord_Nordwar_Glove_L','Lord_Nordwar_Glove_R','Lord_Drawn_Spathion','Lord_Sheathed_Spathion','Lord_R43_Settled_Cape','Lord_R25_AsImported_Donor_Skirt','Lord_Varangian_Bracer_L','Lord_Varangian_Bracer_R']:
 o=bpy.data.objects[name];co,tr=gk.world_mesh(o);np.savez_compressed(OUT/(name+'.npz'),world=co,raw=np.array([v.co[:] for v in o.data.vertices]),triangles=tr)
 report['parts'][name]={'visible':not o.hide_render,'verts':len(co),'raw_verts':len(o.data.vertices),'bounds':[co.min(0).tolist(),co.max(0).tolist()],'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'matrix_world':[list(r) for r in o.matrix_world],'groups':[(g.name,sum(any(t.group==g.index and t.weight>.001 for t in v.groups) for v in o.data.vertices)) for g in o.vertex_groups],'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]}
for n in ['pelvis','spine_01','spine_02','spine_03','clavicle_r','upperarm_r','lowerarm_r','hand_r','clavicle_l','upperarm_l','lowerarm_l','hand_l','index_01_r','middle_01_r','pinky_01_r','thumb_01_r']:
 p=rig.pose.bones[n];report['bones'][n]={'head':list(rig.matrix_world@p.head),'tail':list(rig.matrix_world@p.tail),'basis':[list(r) for r in p.matrix_basis],'matrix':[list(r) for r in p.matrix],'rest':[list(r) for r in p.bone.matrix_local],'constraints':[(c.name,c.type,c.influence) for c in p.constraints]}
(OUT/'intake.json').write_text(json.dumps(report,indent=2));print('## Guard intake',json.dumps({n:{k:v for k,v in d.items() if k in ['visible','verts','bounds','groups']} for n,d in report['parts'].items()}),flush=True)
