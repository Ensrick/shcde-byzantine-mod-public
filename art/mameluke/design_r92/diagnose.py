"""Actual face-bearing anatomy, masks and carrier transforms; no model edits."""
from pathlib import Path
from collections import Counter,defaultdict
import bpy,json,sys,numpy as np
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old
A=json.loads((H.parent/'design_r88/scene_receipt.json').read_text());B=json.loads((H.parent/'design_r89/scene_receipt.json').read_text())
sources={'cataphract':(A['donor_scene'],A['donor_sha256']),'lamellar':(A['source_scene'],A['source_sha256']),'scale':(B['scene'],B['scene_sha256'])};rows={}
for key,(path,sha) in sources.items():
 assert g.sha(path)==sha;bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 names=['CC0_Head_Only','Male_Peasant_Body','Mameluke_Dark_Metal_Lamellar_R8','Cataphract_R83_Full_Original_Torso','Mameluke_R88_Cataphract_R83_Full_Original_Torso'];objects={}
 for n in names:
  o=bpy.data.objects.get(n)
  if not o:continue
  attr=o.data.attributes.new(name='R92_actual_original_id',type='INT',domain='POINT');attr.data.foreach_set('value',np.arange(len(o.data.vertices),dtype=np.int32))
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();vv=np.array([o.matrix_world@v.co for v in me.vertices]);orig=np.array([v.value for v in me.attributes[attr.name].data]);used=sorted({i for p in me.polygons for i in p.vertices});cnt=Counter(tuple(sorted(edge)) for p in me.polygons for edge in p.edge_keys);edges=[list(edge) for edge,c in cnt.items() if c==1];coords=np.array([v.co[:] for v in o.data.vertices])
  low_edges=[ed for ed in edges if max(coords[orig[i],2] for i in ed)<1.415] if n=='CC0_Head_Only' else []
  objects[n]=dict(visible=not o.hide_render,raw_vertices=len(coords),evaluated_vertices=len(vv),face_bearing_vertices=len(used),face_bearing_bounds=[vv[used].min(0).tolist(),vv[used].max(0).tolist()],world=[list(r) for r in o.matrix_world],basis=[list(r) for r in o.matrix_basis],parent_inverse=[list(r) for r in o.matrix_parent_inverse],modifiers=[dict(name=m.name,type=m.type,volume=getattr(m,'use_deform_preserve_volume',None),vertex_group=getattr(m,'vertex_group',None)) for m in o.modifiers],face_world_vertices=vv[used].tolist(),face_original_ids=orig[used].tolist(),lower_boundary_edges=[dict(ids=[int(orig[i]) for i in ed],bind=coords[orig[ed]].tolist(),world=vv[ed].tolist()) for ed in low_edges],geometry=g.geo(o))
  e.to_mesh_clear();o.data.attributes.remove(attr)
 bones={n:dict(rest=[list(r) for r in rig.data.bones[n].matrix_local],pose=[list(r) for r in rig.pose.bones[n].matrix],world=[list(r) for r in rig.matrix_world@rig.pose.bones[n].matrix],basis=[list(r) for r in rig.pose.bones[n].matrix_basis]) for n in ['pelvis','spine_01','spine_02','spine_03','neck_01','Head','clavicle_l','clavicle_r','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r']}
 rows[key]=dict(scene=path,sha256=sha,rig_world=[list(r) for r in rig.matrix_world],bones=bones,objects=objects)
 print('## R92 actual anatomy',key,json.dumps({n:dict(visible=x['visible'],used=x['face_bearing_vertices'],bounds=x['face_bearing_bounds'],lower_boundary_edges=len(x['lower_boundary_edges'])) for n,x in objects.items()}),flush=True)
(H/'anatomy.json').write_text(json.dumps(rows,separators=(',',':')))
# Isolated actual source cut and neck opening. Torso is original Cataphract shape,
# without any R90/R91 collar/pauldron deformation; original head MASK is preserved.
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,8);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU'
keep={'CC0_Head_Only','Mameluke_R88_Cataphract_R83_Full_Original_Torso'}
for o in s.objects:
 if o.type in ['MESH','CURVE']:o.hide_render=o.name not in keep
cam=old.gk.ensure_camera('R92 actual assembly cut proof');O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r92/diagnostic');O.mkdir(parents=True,exist_ok=True);renders=[]
for name,d in [('front',(0,1,-.08)),('side',(1,0,-.08)),('back',(0,-1,-.08))]:
 old.gk.aim_camera(cam,(0,-.315,2.04),d,.54);p=O/(name+'.png');assert not p.exists();old.gk.render_png(cam,p,(480,480));renders.append(dict(name=name,file=str(p),sha256=g.sha(p)));print('## R92 naked neck/body proof',name,flush=True)
(H/'diagnostic_receipt.json').write_text(json.dumps(dict(rows=renders,source_scene=B['scene'],source_sha256=B['scene_sha256'],scope='Source-only diagnostic. Helmet, beard, horse and equipment hidden in memory; original actual head mask remains. No source save.'),indent=2))
