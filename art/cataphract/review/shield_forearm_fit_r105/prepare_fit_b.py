from pathlib import Path
H=Path(__file__).resolve().parent
t=(H/'fit.py').read_text();assert t.count("root.matrix_basis=carrier.matrix_world.inverted()@lo@relative;bpy.context.view_layer.update()")==1
t=t.replace("root.matrix_basis=carrier.matrix_world.inverted()@lo@relative;bpy.context.view_layer.update()",'''# Board clearance is separate from the rear grip target. Raise original straps
# smoothly away from their board feet, preserving rear gripping segments.
board_offset_m=.10
relative=Matrix.Translation(Vector((-board_offset_m,0,0)))@relative
root.matrix_basis=carrier.matrix_world.inverted()@lo@relative;bpy.context.view_layer.update()
edited=[]
for o in pack['parts']:
 o.data=o.data.copy();selected=set()
 for poly in o.data.polygons:
  mat=o.data.materials[poly.material_index]
  if 'Straps' in mat.name:selected.update(poly.vertices)
 if not selected:continue
 # These packages retain an identity part-to-anchor basis; invert it explicitly.
 to_root=o.matrix_basis.copy();to_part=to_root.inverted();d=board_offset_m/scale
 for i in sorted(selected):
  v=o.data.vertices[i];p=to_root@v.co;a=max(0.,min(1.,p.y/.014));a=a*a*(3-2*a);p.y+=d*a;v.co=to_part@p
 edited.append({'object':o.name,'strap_vertices':len(selected),'maximum_rear_extension_m':board_offset_m})
assert len(edited)==1 and edited[0]['strap_vertices']>300
bpy.context.view_layer.update()''')
t=t.replace('R105A','R105B').replace('fit_a_receipt','fit_b_receipt').replace("'status':'ATTACHMENT_FIT_TRIAL_VISUAL_REVIEW_PENDING'","'edited_rear_hardware':edited,'board_outward_offset_m':board_offset_m,'status':'ATTACHMENT_FIT_TRIAL_VISUAL_REVIEW_PENDING'")
t=t.replace("'Only one appended gear anchor transform; original carrier/arms/fists/scene actions/cloth unedited. Rear features identified from actual components. No claim of anatomical contact clearance until checked.'","'Appended gear anchor and selected original rear-strap depth only; original carrier/arms/fists/scene actions/cloth/board geometry/UV/art unedited. Preserve strap board feet; extend rear grip to intact fist. No contact pass claimed until checked.'")
p=H/'fit_b.py';assert not p.exists();p.write_text(t)
t=(H/'render_fit.py').read_text().replace('fit_a','fit_b').replace('R105A','R105B');p=H/'render_fit_b.py';assert not p.exists();p.write_text(t)
