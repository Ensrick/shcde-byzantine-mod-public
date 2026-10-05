"""Read-only native anatomy/skin frame diagnostics."""
from pathlib import Path
R8_FILE=Path(__file__).resolve();p=R8_FILE.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(R8_FILE);HERE=R8_FILE.parent
obj=bpy.data.objects['Male_Peasant_Arms']
for m in obj.modifiers:
 if m.type=='NODES' and any(n.bl_idname=='GeometryNodeDeleteGeometry' for n in m.node_group.nodes):m.show_viewport=False
bpy.context.view_layer.update();co,_=gk.world_mesh(obj);names={g.index:g.name for g in obj.vertex_groups};report={}
for s in 'lr':
 h=rig.pose.bones['hand_'+s];wrist=bindings.forward_height(rig.matrix_world@h.head)
 row=(rig.pose.bones['index_01_'+s].head-rig.pose.bones['pinky_01_'+s].head).normalized()
 knuck=sum((rig.pose.bones[d+'_01_'+s].head for d in ['index','middle','ring','pinky']),Vector())/4
 long=(knuck-h.head).normalized();fore=(h.head-rig.pose.bones['lowerarm_'+s].head).normalized()
 centres={};segments={}
 for digit in ['index','middle','ring','pinky','thumb']:
  n=digit+'_01_'+s;ids=[v.index for v in obj.data.vertices if sum(g.weight for g in v.groups if names[g.group]==n)>.5]
  centres[digit]=list(np.mean(co[ids],axis=0));segments[digit]=[list(bindings.forward_height(rig.matrix_world@rig.pose.bones[n].head)),list(bindings.forward_height(rig.matrix_world@rig.pose.bones[n].tail))]
 geo_row=Vector(centres['index'])-Vector(centres['pinky']);geo_row.normalize()
 report[s]={'hand_matrix':[list(r) for r in h.matrix],'wrist':list(wrist),'knuckle_row_rig':list(row),'knuckle_forward_rig':list(long),'forearm_rig':list(fore),
 'native_bone_long_to_forearm_deg':math.degrees(long.angle(fore)),
 'actual_index_pinky_centroid_row_world':list(geo_row),'actual_row_vs_bone_row_deg':math.degrees(geo_row.angle(row)),
 'finger_centres':centres,'bone_segments':segments}
(HERE/'anatomy_probe.json').write_text(json.dumps(report,indent=2));print('## Native anatomy',json.dumps(report),flush=True)
