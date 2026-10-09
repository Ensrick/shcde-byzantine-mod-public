"""Compare frozen sewn pins to actual chest-transported authored native anchors."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Matrix,Vector
assert ACTION=='climb'
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
setup=json.loads((OUT/'climb_setup.json').read_text());transport=Matrix(setup['guard_transport']);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc.frame_set(0);bpy.context.view_layer.update();chest0=rig.matrix_world@rig.pose.bones['spine_03'].matrix
cloth=[o for o in sc.objects if o.name.startswith('Sword Ladder Overnight R1 cloak | ') and not o.hide_render];assert len(cloth)==2
rows=[]
for o in cloth:
 entry=next(x for x in setup['source_cloth'] if ('Shoulder wrap' in x['name'])==('Shoulder wrap' in o.name));assert len(entry['points'])==len(o.data.vertices)
 for mod in o.modifiers:
  if mod.type=='SOLIDIFY':mod.show_viewport=False
 for f in (0,1,72,143,144):
  sc.frame_set(f);bpy.context.view_layer.update();move=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@chest0.inverted();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();assert len(me.vertices)==len(entry['points'])
  errors=[(ev.matrix_world@me.vertices[i].co-move@transport@Vector(entry['points'][i])).length for i in entry['pins']];ev.to_mesh_clear()
  rows.append(dict(frame=f,garment=o.name,pin_count=len(errors),max_anchor_error_m=max(errors),rms_anchor_error_m=math.sqrt(sum(x*x for x in errors)/len(errors))))
record('pin_anchor_checks.json',dict(candidate_sha256=r['candidate_sha256'],setup_sha256=sha(OUT/'climb_setup.json'),rows=rows,within_2mm=all(x['max_anchor_error_m']<=.002 for x in rows),limits='Exact authored Sewn neck indices against actual evaluated frozen surface with thickness disabled and chest transport. Five phases only; does not certify contact, all cloth frames or neck anatomy.'))
print('PIN_ANCHOR_ERRORS',rows,flush=True)
