from pathlib import Path
import json
H=Path(__file__).resolve().parent
src=(H.parent/'design_r86/build_v3.py').read_text(encoding='utf-8')
src=src.replace("# Donor's authored A pose, in original normalized world units. Front is -Y:","# Donor's authored A pose: forward +Y, proven by helmet face guard and toes.\n# Rotate the full donor to current forward -Y before fitting.\n# Original world units and component IDs retained:")
src=src.replace("original_world=Matrix(di[source_name]['matrix']);parts=di[source_name]['parts'];","original_world=Matrix.Rotation(np.pi,4,'Z')@Matrix(di[source_name]['matrix']);parts=di[source_name]['parts'];\n for part in parts:\n  pp=np.array([original_world@obj.data.vertices[k].co for k in part['ids']]);part['bounds']=[pp.min(0).tolist(),pp.max(0).tolist()]")
src=src.replace("obj.name='Mameluke_R86_Full_Scale_'","obj.name='Mameluke_R87_Complete_Nordwar_'")
src=src.replace("removed_parts=set(range(34))|set(range(109,137))","removed_parts=set() # Complete requested outfit, including belts and medallion.")
src=src.replace("R86_Keep_Outfit_Without_Belts_Or_Donor_Fingers","R87_Keep_Complete_Outfit_Original_Hands")
src=src.replace("R86_Original_Grip_And_Belt_Free_Outfit","R87_Only_Source_Glove_Fingers_Excluded")
src=src.replace("R86_Native_Original_Humanoid_Skin","R87_Native_Original_Humanoid_Skin")
src=src.replace("Mameluke_R86_Source_Scale_","Mameluke_R87_Source_Scale_")
src=src.replace("Mameluke_R86c_Full_Scale_Outfit_Corrected_Regions_Review.blend","Mameluke_R87_Complete_Nordwar_Outfit_Neck_Review.blend")
src=src.replace("(H/'final_scene_receipt.json')","(H/'scene_receipt.json')")
start=src.index("  # Keep exact authored scale normal/roughness")
end=src.index("  bs.inputs['Coat Weight']",start)
src=src[:start]+"  # Complete original donor worn PBR maps; finish variants follow design review.\n"+src[end:]
pos=src.index("\nbpy.context.view_layer.update()\ndef verify():")
neck='''
# Restore the original body neckline under the head. Only a new private copy
# gets a neck mask/material; all original anatomy and weights remain untouched.
body=bpy.data.objects['Male_Peasant_Body'];neck=body.copy();neck.data=body.data.copy();neck.name='Mameluke_R87_Original_Neck_Continuation';s.collection.objects.link(neck)
neck.hide_render=False;neck.hide_set(False)
neck.data.materials.clear();neck.data.materials.append(bpy.data.objects['CC0_Head_Only'].material_slots[0].material)
for p in neck.data.polygons:p.material_index=0
ids=[v.index for v in neck.data.vertices if v.co.z>=1.30 and abs(v.co.x)<.16]
assert len(ids)>50
vg=neck.vertex_groups.new(name='R87_Original_Anatomical_Neck_Only');vg.add(ids,1,'REPLACE')
mm=neck.modifiers.new('R87_Keep_Original_Neck_Only','MASK');mm.vertex_group=vg.name
neck_report=dict(object=neck.name,source=body.name,selected_vertices=len(ids),source_geometry_preserved=True,source_skin_weights_retained=True)
'''
src=src[:pos]+neck+src[pos:]
src=src.replace("fit=fit,hidden=hidden,checks=checks","fit=fit,hidden=hidden,neck=neck_report,donor_forward='+Y; helmet face opening and boot toes',full_donor_torso_vertices=True,checks=checks")
# Remove outdated comments from the retained fitting recipe.
src=src.replace("# front apron and shoulder straps, boot toes, and donor review prove orientation.","# Earlier R86 source-facing identification was wrong; original toe and helmet evidence corrects it.")
src=src.replace("# Mapping fits its actual shoulder/elbow/wrist/hip/knee/ankle landmarks into the","# Mapping fits garment shoulder/elbow/wrist/hip/knee/ankle landmarks into the")
(H/'build.py').write_text(src,encoding='utf-8')
print('R87 full outfit recipe generated')
