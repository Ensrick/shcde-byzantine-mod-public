from pathlib import Path
import sys,json,numpy as np,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_layers as c
sys.path.insert(0,str(H.parent/'design_r93'));import fit
c.open_source();rows=[]
for f in np.arange(1,145.1,4):c.a.frame(float(f));rows.append(c.contact())
c.a.frame(1)
selections={}
for j,name in enumerate(c.ARMOR):
 ids,world,t=c.raw_selection(bpy.data.objects[name]);selections[name]={'selected_count':len(ids),'raw_ids':ids.tolist(),'distal_range_m':[float(t.min()),float(t.max())]}
 mat=bpy.data.materials.new('DIAGNOSTIC cuff '+name);mat.use_nodes=True
 color=(.03,.8,.16,1) if j==0 else (1.,.6,.02,1)
 node=mat.node_tree.nodes.get('Principled BSDF');node.inputs['Base Color'].default_value=color;node.inputs['Emission Color'].default_value=color;node.inputs['Emission Strength'].default_value=.7
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.002)
 marker=bpy.context.object;marker.name='DIAGNOSTIC cuff '+name;marker.location=world[0];marker.data.materials.append(mat)
 for p in world[1:]:
  ob=bpy.data.objects.new('DIAGNOSTIC cuff '+name,marker.data);bpy.context.collection.objects.link(ob);ob.location=p
cam=fit.setup_render(8);s=bpy.context.scene;s.cycles.use_denoising=True;s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=2
prior=json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'));shot=next(r for r in prior['images'] if r['name']=='grip_detail')
fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m'])
dest=Path('C:/Users/danjo/Downloads/Mameluke_R100_Cuff_Review/source_cuff_layers_selection.png');assert not dest.exists();fit.old.gk.render_png(cam,dest,(900,900))
assert c.a.g.sha(c.S['scene'])==c.S['scene_sha256']
(H/'two_layer_baseline.json').write_text(json.dumps({'source_sha256':c.S['scene_sha256'],'selections':selections,'checks':rows,'observed_max_crossings':max(r['crossing_pairs'] for r in rows),'proof':str(dest),'proof_sha256':c.a.g.sha(dest),'legend':'Green: scale-suit cuff. Amber: additional gauntlet cuff contained in the donor boots/gloves mesh. Spatial wrist envelope excludes unrelated weighted waist parts. Diagnostic markers are never saved in a candidate.'},indent=2),encoding='utf-8')
print('## Two-layer source contacts and proof',max(r['crossing_pairs'] for r in rows),{k:v['selected_count'] for k,v in selections.items()},flush=True)
