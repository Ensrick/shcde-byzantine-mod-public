"""Exact-camera/pose color-only before/after proof; never save temporary old colors."""
from pathlib import Path
p=Path(__file__).with_name('render_soft_r20.py');exec(compile(p.read_text().split('requested=sys.argv[-1]')[0],str(p),'exec'))
cam.location=views['front'];cam.rotation_euler=(Vector((-.15,-.35,1.22))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.7;scene.frame_set(0);bpy.context.view_layer.update()
for row in meta['pants_material_changes']:
 mat=bpy.data.materials[row['name']];bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=row['old_rgba'];mat.diffuse_color=row['old_rgba']
gk.render_png(cam,ROOT/'pants_before_same_pose.png',(320,432));assert sha(bpy.data.filepath)==meta['candidate_sha256'];print('## R20 color-only comparison rendered',flush=True)
