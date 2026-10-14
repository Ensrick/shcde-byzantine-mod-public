"""Use the already fitted native cuff as a local garment part; never edit hand."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
GROUP='MAM_R103_Lamellar_Cuff_Visibility'
NEW=[]

def apply():
 # Existing lamellar forearm/boots mesh and both approved fitted scale meshes
 # stay raw-exact. Masks confine the fitting to the real distal right cuff.
 ob=bpy.data.objects[f.CUFF];v,tri=f.mesh(ob);assert len(v)==len(ob.data.vertices)
 t,r=f.c.inside(v);mapping={g.index:g.name for g in ob.vertex_groups}
 cut=[q.index for q in ob.data.vertices if t[q.index]>-.015 and r[q.index]<.095 and f.c.common.weights(q,mapping,f.RIGHT_GROUPS)>.8]
 assert len(cut)>100
 group=ob.vertex_groups.new(name=GROUP);group.add(list(range(len(v))),1,'REPLACE');group.add(cut,0,'REPLACE');mask=ob.modifiers.new(GROUP,'MASK');mask.vertex_group=group.name;mask.show_render=True;mask.show_viewport=True
 rows=[]
 for key,name in [('bracer',f.c.ARMOR[1]),('sleeve',f.c.a.TORSO)]:
  source=bpy.data.objects[name];assert 'R103_COPY_RAW_ID' not in source.data.attributes
  attribute=source.data.attributes.new('R103_COPY_RAW_ID','INT','POINT');attribute.data.foreach_set('value',np.arange(len(source.data.vertices),dtype=np.int32));source.data.update();bpy.context.view_layer.update()
  e=source.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();world=np.array([list(e.matrix_world@p.co) for p in me.vertices]);raw=np.empty(len(world),np.int32);me.attributes['R103_COPY_RAW_ID'].data.foreach_get('value',raw);e.to_mesh_clear();source.data.attributes.remove(attribute);source.data.update();bpy.context.view_layer.update()
  axis,rad=f.c.inside(world);names={g.index:g.name for g in source.vertex_groups}
  keep=[int(raw[i]) for i in range(len(world)) if axis[i]>-.095 and rad[i]<.095 and f.c.common.weights(source.data.vertices[int(raw[i])],names,f.RIGHT_GROUPS|{'hand_r'})>.8]
  assert len(keep)>30
  child=source.copy();child.data=source.data.copy();child.name='Mameluke_R103_Fitted_Lamellar_Cuff_'+key;bpy.context.scene.collection.objects.link(child);child.hide_render=False;child.hide_viewport=False;child.hide_set(False)
  vg=child.vertex_groups.new(name='MAM_R103_Local_Cuff_Only');vg.add(keep,1,'REPLACE');m=child.modifiers.new('MAM_R103_Local_Cuff_Only','MASK');m.vertex_group=vg.name;m.show_render=True;m.show_viewport=True
  ee=child.evaluated_get(bpy.context.evaluated_depsgraph_get());mm=ee.to_mesh();assert len(mm.polygons)>30
  totals={}
  for p in keep:
   for weight in source.data.vertices[p].groups:
    n=names[weight.group];totals[n]=totals.get(n,0)+weight.weight
  rows.append({'object':child.name,'source':name,'keep_vertex_ids':keep,'source_geometry_sha256':f.c.a.g.geo(source),'actual_faces':len(mm.polygons),'actual_weight_totals':totals});ee.to_mesh_clear()
 bpy.context.view_layer.update()
 return {'operation':'Local fitted native R101 complete cuff/sleeve over original R102 lamellar outfit; same right forearm/twist/hand weight coverage. Original hand/visibility/geometry/fingers/poses/grip and all raw original bracer data retained. Source parts kept hidden and unchanged.','lamellar_hidden_vertices':cut,'added':rows,'nominal_selection_overlap_m':.080}

if __name__=='__main__':
 sys.path.insert(0,str(H.parent/'design_r93'));import fit
 f.open_source();delta=apply();out=f.O/'proof_complete_cuff';assert not out.exists();out.mkdir(parents=True)
 bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text())['images']}
 cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True;shot=bank['grip_detail'];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);fit.old.gk.render_png(cam,out/'grip_detail.png',(900,900))
 (H/'proof_complete_cuff.json').write_text(json.dumps({'source':f.S['scene_sha256'],'delta':delta,'image':str(out/'grip_detail.png')},indent=2),encoding='utf-8');print('## fitted cuff reuse proof saved',flush=True)
