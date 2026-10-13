from pathlib import Path
import sys,json
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff as c
sys.path.insert(0,str(H.parent/'design_r93'));import fit
c.open_source();ids,v,t=c.raw_selection()
assert len(ids)==190
out=Path('C:/Users/danjo/Downloads/Mameluke_R100_Cuff_Review');assert not out.exists();out.mkdir()
mat=bpy.data.materials.new('DIAGNOSTIC selected cuff vertices only');mat.use_nodes=True
node=mat.node_tree.nodes.get('Principled BSDF');node.inputs['Base Color'].default_value=(.03,.8,.16,1);node.inputs['Emission Color'].default_value=(.03,.8,.16,1);node.inputs['Emission Strength'].default_value=.7
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.002)
marker=bpy.context.object;marker.name='DIAGNOSTIC cuff selected vertex '+str(int(ids[0]));marker.location=v[ids[0]];marker.data.materials.append(mat)
for i in ids[1:]:
 o=bpy.data.objects.new('DIAGNOSTIC cuff selected vertex '+str(int(i)),marker.data);bpy.context.collection.objects.link(o);o.location=v[i]
cam=fit.setup_render(8);s=bpy.context.scene;s.cycles.use_denoising=True;s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=2
previous=json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'))
shot=next(r for r in previous['images'] if r['name']=='grip_detail')
fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m'])
dest=out/'source_cuff_selection.png';fit.old.gk.render_png(cam,dest,(900,900))
assert c.a.g.sha(c.S['scene'])==c.S['scene_sha256']
(H/'selection_proof.json').write_text(json.dumps({'source_sha256':c.S['scene_sha256'],'selected_raw_vertex_ids':ids.tolist(),'selected_count':len(ids),'proof':str(dest),'sha256':c.a.g.sha(dest),'legend':'Green native markers identify the 190 distal right-cuff armor vertices; actual hand/fingers and original mesh unchanged. Markers are diagnostic only, never saved into a native candidate.'},indent=2),encoding='utf-8')
