"""Reuse the source-topology and native-render checks, adding strict R84 scope."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H.parent/'full_scale_r83/render.py').read_text(encoding='utf-8')
s=s.replace("(H/'original_receipt.json')","(H/rec['original_armor_receipt'])")
anchor="# Renderer only: keep one actual equipped shield; stored variants untouched."
checks="""# R84 changes only three visibility flags; every mesh/material/rig is exact.
proof=rec['r84_preservation']
assert c.rig_hash(rig)==proof['rig_hash']
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in proof['mesh_hashes'].items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in proof['material_hashes'].items())
for name,st in proof['object_states'].items():
 allowed=dict(st)
 if name in proof['changed_visibility_only']:
  allowed['hide_render']=name==rec['inactive_donor_helmet'];allowed['hide_viewport']=name==rec['inactive_donor_helmet']
 assert json.loads(json.dumps(c.state(bpy.data.objects[name])))==allowed,name
assert not bpy.data.objects['Cataphract_Helmet'].hide_render
assert not bpy.data.objects['Cataphract_Plume'].hide_render
assert bpy.data.objects[rec['inactive_donor_helmet']].hide_render
"""
assert anchor in s;s=s.replace(anchor,checks+anchor)
s=s.replace("'source_rig_and_fists_unchanged':True,","'source_rig_and_fists_unchanged':True,'r84_only_three_visibility_flags_changed':True,'original_cataphract_helmet_and_plume_restored_exactly':True,'donor_helmet_hidden':True,'body_armor_vertices_unchanged':11680,'body_armor_components_retained':346,")
(H/'render.py').write_text(s,encoding='utf-8')
c=(H.parent/'full_scale_r83/compose.py').read_text(encoding='utf-8')
c=c.replace("tile('original_','original_full_review.jpg');tile('','mounted_full_review.jpg')","tile('','mounted_full_review.jpg')")
c=c.replace("['original_full_review.jpg','mounted_full_review.jpg']","['mounted_full_review.jpg']")
c=c.replace("'Mounted full set: '","'Full body + original helmet: '")
(H/'compose.py').write_text(c,encoding='utf-8')
