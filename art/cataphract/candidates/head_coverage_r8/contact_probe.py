import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/head_coverage_r8'
sys.path[:0]=[str(HERE),str(R/'art/tools')]
import armor,gear_kit as gk
head=bpy.data.objects[armor.HEAD];neck=bpy.data.objects[armor.NECK];horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
rig=next(m.object for m in horse.modifiers if m.type=='ARMATURE');inv=(rig.matrix_world@rig.pose.bones['Head'].matrix).inverted()
out={}
for name in [armor.OLD_HEAD,armor.OLD_NECK]:
 ob=bpy.data.objects[name];before=ob.hide_viewport;co,tr=gk.world_mesh(ob)
 ob.hide_viewport=False;bpy.context.view_layer.update();co2,tr2=gk.world_mesh(ob)
 out[name+' visibility diagnosis']={'hidden_triangles':len(tr),'enabled_triangles':len(tr2),
  'enabled_blanket_contacts':len(gk.world_bvh(ob).overlap(gk.world_bvh(bpy.data.objects['Cataphract_R6_Team_Saddle_Blanket'])))}
 # Leave enabled only in this unsaved diagnostic so all following baseline queries evaluate its modifiers.
out['new head / original neck']={'triangle_pairs':len(gk.world_bvh(head).overlap(gk.world_bvh(bpy.data.objects[armor.OLD_NECK])))}
blanket=bpy.data.objects['Cataphract_R6_Team_Saddle_Blanket']
for name in [armor.OLD_HEAD,armor.OLD_NECK,armor.HEAD,armor.NECK]:
 ob=bpy.data.objects[name];p,tr=gk.world_mesh(ob);pairs=gk.world_bvh(ob).overlap(gk.world_bvh(blanket))
 inds=sorted({a for a,b in pairs});centres=np.array([list(rig.matrix_world.inverted()@Vector(p[tr[i]].mean(0))) for i in inds])
 row={'triangle_pairs':len(pairs),'crossed_triangles':len(inds)}
 if len(centres):row.update(min=centres.min(0).tolist(),max=centres.max(0).tolist())
 out[name+' / blanket']=row
for ob in (head,neck):
 for other in (horse,neck if ob==head else head):
  p,tr=gk.world_mesh(ob);pairs=gk.world_bvh(ob).overlap(gk.world_bvh(other))
  inds=sorted({a for a,b in pairs});centres=np.array([list(inv@Vector(p[tr[i]].mean(0))) for i in inds])
  row={'triangle_pairs':len(pairs),'unique_crossed_triangles':len(inds)}
  if len(centres):row.update(min=centres.min(0).tolist(),max=centres.max(0).tolist(),Y_hist=np.histogram(centres[:,1],[-.2,-.07,0,.07,.15,.25,.4])[0].tolist(),Z_hist=np.histogram(centres[:,2],[-.6,-.25,-.1,0,.1,.3])[0].tolist())
  out[ob.name+' / '+other.name]=row
 for modifier in ['Fit_actual_horse_surface','Dense_skin_fit']:
  if not ob.modifiers.get(modifier):continue
  m=ob.modifiers[modifier];before=(m.show_viewport,m.show_render);m.show_viewport=False;m.show_render=False;bpy.context.view_layer.update()
  out[ob.name+' without '+modifier]={'horse_contacts':len(gk.world_bvh(ob).overlap(gk.world_bvh(horse)))}
  m.show_viewport,m.show_render=before;bpy.context.view_layer.update()
(OUT/'contact_diagnostic.json').write_text(json.dumps(out,indent=2));print('## head contact diagnosis',json.dumps(out),flush=True)
