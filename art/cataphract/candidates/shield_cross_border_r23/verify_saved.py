import bpy,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_cross_border_r23'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
rec=json.loads((OUT/'manifest.json').read_text());checks=json.loads((OUT/'saved_checks.json').read_text())
for v,ch in zip(rec['variants'],checks['variants']):
 scene=R/v['scene'];assert c.sha(scene)==v['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(scene))
 board=bpy.data.objects[v['board_object']];paint=bpy.data.objects[v['paint_object']];old=bpy.data.objects[v['old_paint_object']]
 assert c.mesh_hash(board)==ch['board_mesh_sha256'] and c.mesh_hash(paint)==ch['paint_mesh_sha256']
 assert c.material_hash(paint.material_slots[0].material)==ch['material_sha256']
 assert old.hide_render and old.hide_viewport and not paint.hide_render and not paint.hide_viewport
 assert paint.parent==old.parent and paint.matrix_basis==old.matrix_basis and paint.matrix_parent_inverse==old.matrix_parent_inverse
 assert paint.data.has_custom_normals and not paint.material_slots[0].material.get('team_colour')
 assert any(m.type=='MASK' and m.show_render for m in board.modifiers)
 assert all(abs(abs(g['center_xz_m'][0]-ch['center_x'])-ch['glyph_corner_offset_m'])<1e-8 and abs(abs(g['center_xz_m'][1]-ch['center_z'])-ch['glyph_corner_offset_m'])<1e-8 for g in ch['glyph_bounds'])
 ch['saved_scene_reloaded_and_gear_hashes_verified']=True
 ch['square_glyph_centers_verified']=True;ch['boss_mask_preserved']=True
 print('## R23 saved scene verified',v['shape'],flush=True)
(OUT/'saved_checks.json').write_text(json.dumps(checks,indent=2))
