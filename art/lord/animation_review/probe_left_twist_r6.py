from pathlib import Path
p=Path(__file__).with_name('left_overhand_r6.py')
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
names=['upperarm_l','lowerarm_l',TWIST,'hand_l']
report={n:{'matrix':[list(row) for row in rig.pose.bones[n].matrix],
           'basis':[list(row) for row in rig.pose.bones[n].matrix_basis],
           'head':list(rig.pose.bones[n].head),'tail':list(rig.pose.bones[n].tail),
           'rotation_mode':rig.pose.bones[n].rotation_mode,
           'rest':[list(row) for row in rig.data.bones[n].matrix_local]} for n in names}
report['source_width']=R5['palms']['l']['source_width_axis_lowerarm_local']
for n in ['Lord_Varangian_Bracer_L','Lord_Nordwar_Glove_L','Lord_lowerarm_l_Vertical_Plates']:
 o=bpy.data.objects[n];report[n]={'materials':[m.name for m in o.data.materials],
   'vertex_groups':[g.name for g in o.vertex_groups],
   'modifiers':[(m.name,m.type,m.show_viewport) for m in o.modifiers]}
(OUT/'twist_probe.json').write_text(json.dumps(report,indent=2))
print('## Twist diagnostic',json.dumps(report),flush=True)
