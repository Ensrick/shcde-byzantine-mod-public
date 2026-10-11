"""Actual saved equipped regions; reads only, no scene save."""
import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_idle_r1';S=R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend'
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rows={}
for name in ['Male_Peasant_Arms','Varangian_Armour_BG']:
 o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();rows[name]={}
 for side in 'lr':
  group=o.vertex_groups['lowerarm_'+side].index;ids=[v.index for v in m.vertices if sum(g.weight for g in v.groups if g.group==group)>.75];selected=set(ids);ts=[tuple(t.vertices) for t in m.loop_triangles if all(i in selected for i in t.vertices)];rows[name][side]={'vertices':len(ids),'triangles':len(ts),'world_bounds':[[min((e.matrix_world@m.vertices[i].co)[a] for i in ids),max((e.matrix_world@m.vertices[i].co)[a] for i in ids)] for a in range(3)]}
 e.to_mesh_clear()
board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];out={'source_sha256':hashlib.file_digest(S.open('rb'),'sha256').hexdigest(),'forearm_regions':rows,'shield_hierarchy':[{'name':o.name,'type':o.type,'visible':not o.hide_render,'parent':o.parent.name if o.parent else None} for o in [board]+list(board.children_recursive)]};(O/'anatomy_probe.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(rows),flush=True)
