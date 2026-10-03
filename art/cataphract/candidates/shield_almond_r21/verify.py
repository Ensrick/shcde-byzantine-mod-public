import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_almond_r21'
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import common as c,gear_kit as gk
rec=json.loads((OUT/'manifest.json').read_text());results=[]
assert c.sha(R/rec['source'])==rec['source_sha256'] and c.sha(R/rec['donor'])==rec['donor_sha256']
for v in rec['variants']:
 assert c.sha(R/v['scene'])==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/v['scene']))
 p=rec['protected']
 for n,h in p['meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
 for n,h in p['rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
 for n,h in p['materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
 for n,s in p['states'].items():
  a=c.state(bpy.data.objects[n])
  if n in ['Cataphract_Shield','Cataphract_White_Chevrons_R14']:
   assert a['hide_render'] and a['hide_viewport'];a['hide_render']=s['hide_render'];a['hide_viewport']=s['hide_viewport']
  assert c.digest(a)==c.digest(s),n
 board=bpy.data.objects[v['board_object']];paint=bpy.data.objects[v['paint_object']]
 assert c.mesh_hash(board)==rec['new_board_mesh_sha256'];assert c.mesh_hash(paint)==rec['patterns'][v['pattern']]['mesh_sha256'];assert paint.data.has_custom_normals
 assert c.digest(c.state(board))==c.digest(v['board_state']);assert c.digest(c.state(paint))==c.digest(v['paint_state'])
 for n,h in rec['new_materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
 # Original prepared UVs/topology preserved exactly; only a rigid uniform fit.
 with bpy.data.libraries.load(str(R/rec['donor']),link=False) as (src,dst):dst.meshes=['Kite_Shield_Model']
 native=dst.meshes[0];assert len(native.vertices)==len(board.data.vertices)
 inverse=Matrix(rec['fit_matrix']).inverted();drift=max((inverse@v.co-native.vertices[v.index].co).length for v in board.data.vertices)
 assert drift<2e-7,drift
 assert [[tuple(x.uv) for x in layer.data] for layer in board.data.uv_layers]==[[tuple(x.uv) for x in layer.data] for layer in native.uv_layers]
 # The armpad back stays exactly on the existing pad anchor.
 fitted=Matrix(rec['fit_matrix'])@Vector((0,-.010,0));anchor=(fitted-Vector(rec['original_pad_anchor'])).length
 assert anchor<1e-6,anchor
 # Paint follows rigidly in the board-local frame, including 8 facings.
 carrier=bpy.data.objects['Review_Turntable'];old=carrier.rotation_euler.copy();base=board.matrix_world.inverted()@paint.matrix_world;maxfollow=0
 for angle in range(0,360,45):
  carrier.rotation_euler.z=np.radians(angle);bpy.context.view_layer.update();actual=board.matrix_world.inverted()@paint.matrix_world
  maxfollow=max(maxfollow,max(abs(a-b) for ra,rb in zip(base,actual) for a,b in zip(ra,rb)))
 carrier.rotation_euler=old;bpy.context.view_layer.update();assert maxfollow<2e-6,maxfollow
 co,tr=gk.world_mesh(board);assert len(tr)>7500
 masked={x.index for x in board.data.vertices if any(g.group==board.vertex_groups['R21_Central_Boss'].index and g.weight==1 for g in x.groups)}
 native.calc_loop_triangles();removed=sum(all(i in masked for i in t.vertices) for t in native.loop_triangles)
 assert len(tr)==len(native.loop_triangles)-(removed if v['boss_removed'] else 0)
 results.append({'pattern':v['pattern'],'color':v['color'],'scene_sha256':v['scene_sha256'],'preserved_counts':{k:len(x) for k,x in p.items()},'inverse_fit_max_vertex_error_m':drift,'arm_pad_anchor_error_m':anchor,'paint_follow_max_matrix_error':maxfollow,'boss_removed':v['boss_removed'],'mask_vertex_count':rec['boss_mask_vertices'],'board_triangles':len(tr)})
 print('## almond verified',v['pattern'],v['color'],len(tr),flush=True)
(OUT/'saved_checks.json').write_text(json.dumps({'variants':results,'coverage':'Static model, arm-pad fitting and shield rigid follow only. Original rider, hands, rig, horse, armor and materials unchanged. No full-action, cloth or in-game acceptance.','author_review':'pending','installed':False},indent=2))
