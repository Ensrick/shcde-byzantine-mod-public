import bpy,sys,json,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_no_boss_r20'
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import common as c,gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());results=[]
for v in rec['variants']:
 assert c.sha(R/v['source'])==v['source_sha256'] and c.sha(R/v['scene'])==v['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(R/v['scene']));p=v['protected']
 for n,h in p['meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
 for n,h in p['rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
 for n,h in p['materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
 for n,s in p['states'].items():
  actual=c.state(bpy.data.objects[n])
  if n==v['paint_object']:
   assert c.digest(actual)==c.digest(v['paint_state']);actual=s
  if n=='Cataphract_Shield':
   assert actual['hide_render'] and actual['hide_viewport'];actual['hide_render']=s['hide_render'];actual['hide_viewport']=s['hide_viewport']
  assert c.digest(actual)==c.digest(s),n
 for n,h in v['private_materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
 ob=bpy.data.objects[v['board_object']];original=bpy.data.objects['Cataphract_Shield'];assert ob.parent==original
 assert c.mesh_hash(ob)==v['private_board_hash']
 temp=ob.copy();temp.data=ob.data.copy();temp.vertex_groups.remove(temp.vertex_groups['R20_Central_Boss_And_Front_Rivets'])
 assert c.mesh_hash(temp)==c.mesh_hash(original);bpy.data.objects.remove(temp)
 me=original.data;me.calc_loop_triangles();sel=set(v['selected_vertices'])
 removed=[p for p in me.polygons if all(i in sel for i in p.vertices)];assert len(removed)==228
 assert all(p.material_index==1 for p in removed)
 expected=len(me.loop_triangles)-sum(all(i in sel for i in t.vertices) for t in me.loop_triangles)
 co,tr=gk.world_mesh(ob);assert len(tr)==expected,(len(tr),expected)
 assert all(x not in sel for t in me.loop_triangles if t.material_index==0 for x in t.vertices)
 assert not bpy.data.objects[v['paint_object']].hide_render
 results.append({'pattern':v['pattern'],'scene_sha256':v['scene_sha256'],'preserved_counts':{k:len(x) for k,x in p.items()},'boss_front_rivet_vertices_masked':len(sel),'steel_faces_removed':len(removed),'remaining_triangles':len(tr),'board_paint_geometry_and_other_hardware_exact':True,'shader_only_baked_shadow_repair':v['shader_shadow_repair']})
 print('## no-boss verified',v['pattern'],len(sel),len(removed),len(tr),flush=True)
(OUT/'saved_checks.json').write_text(json.dumps({'variants':results,'author_review':'pending','installed':False,'coverage':'All original meshes/UVs/weights, rigs and original materials preserved. State exceptions: hidden original board and active paint private material override. Private board mask removes 228 central steel faces; two private shaders repair the baked boss shadow only, using unchanged adjacent original texture grain. Static correction only, no whole-unit animation or game check.'},indent=2))
