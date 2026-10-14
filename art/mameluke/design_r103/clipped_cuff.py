"""Derive a real cuff surface by clipping faces, not dropping long sleeve faces."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
START=-.080

def derive(name,label):
 source=bpy.data.objects[name];assert not source.data.shape_keys
 assert all(m.type in {'MASK','ARMATURE'} for m in source.modifiers)
 assert 'R103_FACE_RAW_ID' not in source.data.attributes
 att=source.data.attributes.new('R103_FACE_RAW_ID','INT','POINT');att.data.foreach_set('value',np.arange(len(source.data.vertices),dtype=np.int32));source.data.update();bpy.context.view_layer.update()
 e=source.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();world=np.array([list(e.matrix_world@v.co) for v in me.vertices]);raw=np.empty(len(world),np.int32);me.attributes['R103_FACE_RAW_ID'].data.foreach_get('value',raw)
 t,rad=f.c.inside(world);names={g.index:g.name for g in source.vertex_groups}
 selected=(t>START)&(rad<.095)&np.array([f.c.common.weights(source.data.vertices[int(i)],names,f.RIGHT_GROUPS|{'hand_r'})>.8 for i in raw])
 polys=[]
 for p in me.polygons:
  ids=list(p.vertices)
  if not any(selected[ids]) or not all(rad[ids]<.14):continue
  corners=[]
  for i,li in zip(ids,p.loop_indices):
   weights={names[q.group]:q.weight for q in source.data.vertices[int(raw[i])].groups}
   corners.append({'id':('original',int(raw[i])),'world':world[i],'weights':weights,'uv':{l.name:np.array(l.data[li].uv) for l in me.uv_layers},'t':float(t[i])})
  clipped=[]
  for current,previous in zip(corners,corners[-1:]+corners[:-1]):
   inside=current['t']>=START;was=previous['t']>=START
   if inside!=was:
    portion=(START-previous['t'])/(current['t']-previous['t']);weights={n:previous['weights'].get(n,0)*(1-portion)+current['weights'].get(n,0)*portion for n in names.values()}
    clipped.append({'id':('edge',*sorted((previous['id'][1],current['id'][1]))),'world':previous['world']*(1-portion)+current['world']*portion,'weights':weights,'uv':{n:previous['uv'][n]*(1-portion)+current['uv'][n]*portion for n in previous['uv']},'t':START})
   if inside:clipped.append(current)
  if len(clipped)>=3:polys.append((clipped,p.material_index,p.use_smooth))
 e.to_mesh_clear();source.data.attributes.remove(att);source.data.update();bpy.context.view_layer.update();assert len(polys)>20
 arm=next(m for m in source.modifiers if m.type=='ARMATURE');assert not arm.use_deform_preserve_volume and not arm.vertex_group
 rig=arm.object;coords=[];weights=[];index={};faces=[];uvs=[];mats=[];smooth=[];error=0;newpoints=0
 for corners,material,soft in polys:
  face=[]
  for p in corners:
   ident=p['id']
   if ident not in index:
    index[ident]=len(coords);weights.append(p['weights']);matrices=[];ww=[]
    for n,weight in p['weights'].items():
     if weight<=0 or n not in rig.data.bones or not rig.data.bones[n].use_deform:continue
     matrices.append(np.array(rig.matrix_world@rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()@rig.matrix_world.inverted()@source.matrix_world));ww.append(weight)
    assert ww;skin=np.average(matrices,axis=0,weights=ww)
    if ident[0]=='original':co=np.array(source.data.vertices[ident[1]].co)
    else:co=(np.linalg.inv(skin)@np.r_[p['world'],1])[:3];newpoints+=1
    err=float(np.max(np.abs((skin@np.r_[co,1])[:3]-p['world'])));error=max(error,err);assert err<2e-6
    coords.append(co)
   face.append(index[ident])
  faces.append(face);uvs.append([p['uv'] for p in corners]);mats.append(material);smooth.append(soft)
 mesh=bpy.data.meshes.new('R103_Clipped_Cuff_'+label);mesh.from_pydata(coords,[],faces);mesh.update()
 child=bpy.data.objects.new('Mameluke_R103_Fitted_Cuff_'+label,mesh);bpy.context.scene.collection.objects.link(child)
 child.parent=source.parent;child.parent_type=source.parent_type;child.parent_bone=source.parent_bone;child.matrix_parent_inverse=source.matrix_parent_inverse.copy();child.matrix_basis=source.matrix_basis.copy()
 for material in source.data.materials:mesh.materials.append(material)
 for i,slot in enumerate(source.material_slots):child.material_slots[i].link=slot.link;child.material_slots[i].material=slot.material
 for n in names.values():child.vertex_groups.new(name=n)
 for i,row in enumerate(weights):
  for n,weight in row.items():
   if weight>0:child.vertex_groups[n].add([i],weight,'REPLACE')
 for n in uvs[0][0]:
  layer=mesh.uv_layers.new(name=n)
  for p,row in zip(mesh.polygons,uvs):
   for li,point in zip(p.loop_indices,row):layer.data[li].uv=point[n]
 for p,m,soft in zip(mesh.polygons,mats,smooth):p.material_index=m;p.use_smooth=soft
 modifier=child.modifiers.new('R103_Original_Deform','ARMATURE');modifier.object=rig;modifier.use_deform_preserve_volume=False
 bpy.context.view_layer.update()
 return {'object':child.name,'source':name,'source_geometry_sha256':f.c.a.g.geo(source),'vertices':len(coords),'faces':len(faces),'new_clipped_edge_vertices':newpoints,'skin_reconstruction_error_m':error,'start_station_m':START,'geometry_sha256':f.c.a.g.geo(child)}

def apply():
 original=bpy.data.objects[f.CUFF];v,tri=f.mesh(original);assert len(v)==len(original.data.vertices);t,rad=f.c.inside(v);names={g.index:g.name for g in original.vertex_groups}
 cut=[i for i in np.unique(tri) if t[i]>-.015 and rad[i]<.095 and f.c.common.weights(original.data.vertices[int(i)],names,f.RIGHT_GROUPS)>.8]
 group=original.vertex_groups.new(name='MAM_R103_Lamellar_Cuff_Visibility');group.add(list(range(len(v))),1,'REPLACE');group.add(list(map(int,cut)),0,'REPLACE');mask=original.modifiers.new('MAM_R103_Lamellar_Cuff_Visibility','MASK');mask.vertex_group=group.name
 parts=[derive(f.c.ARMOR[1],'bracer'),derive(f.c.a.TORSO,'sleeve')]
 return {'operation':'Face-clipped native R101 cuff/sleeve on original R102 lamellar outfit; source UVs/materials/skin weights retained and cut-edge weights interpolated with verified inverse skin. Only distal old lamellar bracer visibility adjusted; original hand and fist completely unchanged.','lamellar_hidden_vertices':list(map(int,cut)),'added':parts,'cut_start_m':START}

if __name__=='__main__':
 sys.path.insert(0,str(H.parent/'design_r93'));import fit
 f.open_source();delta=apply();out=f.O/'proof_face_clip';assert not out.exists();out.mkdir(parents=True)
 bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text())['images']}
 cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True;shot=bank['grip_detail'];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);fit.old.gk.render_png(cam,out/'grip_detail.png',(900,900))
 (H/'proof_face_clip.json').write_text(json.dumps({'source':f.S['scene_sha256'],'delta':delta,'image':str(out/'grip_detail.png')},indent=2),encoding='utf-8');print('## actual face-clipped cuff proof saved',delta['added'],flush=True)
