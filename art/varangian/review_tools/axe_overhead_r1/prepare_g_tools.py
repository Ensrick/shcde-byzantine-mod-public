"""Saved checker/media adapters for bounded additive garment candidate G."""
from pathlib import Path
H=Path(__file__).resolve().parent
s=(H/'check_f.py').read_text().replace('build_receipt_f.json','build_receipt_g.json').replace('manifest_f.json','manifest_g.json')
s=s.replace("sc,rig=scene(C);board=", "build={'fitting_key':b['new_shape_key']};sc,rig=scene(C);board=")
a=s.index("allowed=set(b['allowed_body_bones'])")
s=s[:a]+'''patch=read(O/b['fitting_report']);key=bpy.data.objects[patch['mesh']].data.shape_keys.key_blocks[patch['new_shape_key']];base=bpy.data.objects[patch['mesh']].data.shape_keys.key_blocks[0]
demand(patch['support_vertices']<=150 and patch['maximum_world_displacement_m']<=.025,'Bounded sleeve fit escaped declared support')
for i,v in enumerate(key.data):demand((v.co-base.data[i].co-Vector(patch['local_delta'].get(str(i),(0,0,0)))).length<2e-6,'New garment key payload escaped frozen support')
'''+s[a:]
s=s.replace("f=j/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();pr=", "f=j/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();demand(abs(key.value-patch['rows'][j]['key_value'])<2e-6,'Garment fit envelope differs from frozen native checks');pr=")
(H/'check_g.py').write_text(s)
for a,b in [('proof_f','proof_g'),('render_f','render_g'),('package_f','package_g'),('encode_f','encode_g')]:
 s=(H/(a+'.py')).read_text().replace('build_receipt_f.json','build_receipt_g.json').replace('manifest_f.json','manifest_g.json').replace('proof_f','proof_g').replace('proof_receipt_f','proof_receipt_g').replace('PHASE_VISUAL_F','PHASE_VISUAL_G').replace('frames_f','frames_g').replace('render_receipt_f','render_receipt_g').replace('video_inputs_f','video_inputs_g').replace('_f_bank_','_g_bank_').replace('media_receipt_f','media_receipt_g').replace('_{view}_f.mp4','_{view}_g.mp4').replace('video_receipt_f','video_receipt_g');(H/(b+'.py')).write_text(s)
print('G_ACTUAL_CHECK_AND_MEDIA_HELPERS_READY')
