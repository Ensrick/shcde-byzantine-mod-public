from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F)
print('## Lord equipment parents',json.dumps({o.name:{'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'modifiers':[(m.name,m.type,m.show_viewport) for m in o.modifiers]} for o in bpy.data.objects if o.type=='MESH' and not o.hide_render}),flush=True)
print('## Lord body matrices',json.dumps({n:[list(row) for row in rig.pose.bones[n].matrix] for n in ['root','pelvis','spine_01','spine_02','spine_03','neck_01','Head','foot_l','foot_r']}),flush=True)
src=json.loads((ART/'reference_workflow/renderer/output/kaykit_twohand_chop/joints.json').read_text())['samples']
q0={n:Matrix(src[0]['bones'][n]['matrix_world']).to_quaternion() for n in ['hips','chest','head']}
print('## Source body deltas',json.dumps([{'f':s['source_frame'],'rotvec_deg':{n:list((Matrix(s['bones'][n]['matrix_world']).to_quaternion()@q0[n].inverted()).to_exponential_map()*180/math.pi) for n in q0}} for s in src[::4]]),flush=True)
