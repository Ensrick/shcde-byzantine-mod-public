"""Isolated current-scale walking sprite pilot, one finish, eight native facings."""
from pathlib import Path
import bpy,json,sys,math,hashlib,time
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';O=W/'raw_v2'/'walk';O.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import render_sprites as rs,gear_kit as gk,common as c
cfg=json.loads((H/'sprite_config.json').read_text(encoding='utf8'));spec=next(a for a in json.loads((H/'approved_sources.json').read_text(encoding='utf8'))['actions'] if a['action']=='walk');p=R/spec['scene'];assert c.sha(p)==spec['sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
source=json.loads((R/spec['receipt']).read_text(encoding='utf8'));assert all(c.mesh_hash(bpy.data.objects[n])==h for n,h in source['all_saved_mesh_hashes'].items())
visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground']
assert len(visible)>25 and any(o.name.startswith('R92_') for o in visible)
# Native source already hides unused equipment; remove no approved model parts.
for o in s.objects:
 if o.type in ['LIGHT','CAMERA'] or o.name=='Ground':o.hide_render=True
rs.setup_render(cfg,64);lighting=rs.setup_lights(cfg,cfg['lighting']['preset']);cam=rs.Camera(cfg)
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices();gpu=[d for d in prefs.devices if d.type=='OPTIX'];assert gpu
for d in prefs.devices:d.use=d in gpu
s.cycles.device='GPU';s.render.threads=2
# Team eligibility is authored on the 3D surface, including the original shield
# artwork's alpha-derived eligibility; no RGB image threshold or manual bitmap mask.
materials={slot.material.name:slot.material for o in visible for slot in o.material_slots if slot.material}
team_report=[]
for o in visible:
 marked=[i for i,slot in enumerate(o.material_slots) if slot.material and slot.material.get('team_colour')]
 if marked:
  attr=o.data.attributes.get('sprite_team') or o.data.attributes.new('sprite_team','FLOAT','FACE')
  vals=np.array([1.0 if poly.material_index in marked else 0.0 for poly in o.data.polygons],dtype=np.float32);attr.data.foreach_set('value',vals);o.data.update();team_report.append({'object':o.name,'team_faces':int(vals.sum())})
 if o.name.startswith('R77_'):o['sprite_shield']=1.0
 else:o['sprite_shield']=0.0
 o['sprite_spear']=0.0
neutral=.67;depth=.56
for m in materials.values():
 if m.get('team_colour'):
  nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');tint=nt.nodes.get(m.get('team_colour_tint_node',''))
  if tint:tint.outputs[0].default_value=(neutral,neutral,neutral,1)
  elif nt.nodes.get('R36_Team_Depth'):
   n=nt.nodes['R36_Team_Depth'];assert not n.inputs[0].is_linked;n.inputs[0].default_value=(neutral,)*3
  else:
   assert not bs.inputs['Base Color'].is_linked,m.name;bs.inputs['Base Color'].default_value=(neutral*depth,)*3+(1,)
 elif m.get('team_color_region'):
  n=m.node_tree.nodes.get('SHCDE_Team_Color');assert n,m.name;n.outputs[0].default_value=(neutral*depth,)*3+(1,)
maskm={}
for name,m in materials.items():
 mask=m.copy();mask.name='R98_3D_Mask_'+name;mask.use_nodes=True;nt=mask.node_tree
 out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');em=nt.nodes.new('ShaderNodeEmission');em.inputs['Strength'].default_value=1
 eligible=nt.nodes.get('Sprite_Team_Mask_R11')
 attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_type='GEOMETRY';attr.attribute_name='sprite_team'
 comb=nt.nodes.new('ShaderNodeCombineColor');nt.links.new(eligible.outputs[0] if eligible else attr.outputs['Fac'],comb.inputs['Red'])
 shield=nt.nodes.new('ShaderNodeAttribute');shield.attribute_type='OBJECT';shield.attribute_name='sprite_shield';nt.links.new(shield.outputs['Fac'],comb.inputs['Green'])
 nt.links.new(comb.outputs[0],em.inputs['Color']);nt.links.new(em.outputs[0],out.inputs['Surface']);maskm[name]=mask
sources=visible
for o in sources:o.hide_render=True
clones=[];native_matrices={};active_frame=None;active_pass='beauty'
def snapshot(frame):
 global clones,native_matrices,active_frame
 if active_frame==frame:return
 for o in clones:
  mesh=o.data;bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(mesh)
 clones=[];native_matrices={};s.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 for original in sources:
  e=original.evaluated_get(dg);mesh=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg)
  ob=bpy.data.objects.new('R98_Snapshot_'+original.name,mesh);s.collection.objects.link(ob);ob.matrix_world=e.matrix_world.copy();ob['sprite_shield']=float(original.get('sprite_shield',0));ob['sprite_spear']=0.0
  for slot,old in zip(ob.material_slots,original.material_slots):slot.link='OBJECT';slot.material=old.material if active_pass=='beauty' else maskm[old.material.name]
  clones.append(ob);native_matrices[ob.name]=e.matrix_world.copy()
 active_frame=frame;bpy.context.view_layer.update()
def turn(theta):
 rot=Matrix.Rotation(theta,4,'Z')
 for o in clones:o.matrix_world=rot@native_matrices[o.name]
 bpy.context.view_layer.update()
records=[];margin=cfg['canvas']['margin_px'];shear=cfg['shadow']['shear'];ground=cfg['ground_z'];topology=None
# First complete geometry pass. Two source phases additionally prove that
# world-space cloth caches turn exactly once with the horse and rider.
for j,frame in enumerate(range(32)):
 snapshot(frame);turn(0);base={o.name:gk.world_mesh(o) for o in clones}
 for facing in range(8):
  theta=math.radians((3-facing)*45);turn(theta);rot=np.array(Matrix.Rotation(theta,3,'Z'));points=[];shadowpts=[];tris=[];off=0;drift=0
  for o in clones:
   xyz,tri=gk.world_mesh(o);expected=base[o.name][0]@rot.T
   assert xyz.shape==expected.shape;drift=max(drift,float(np.abs(xyz-expected).max()));points.append(cam.to_px(xyz))
   z=np.maximum(xyz[:,2]-ground,0);q=np.stack([xyz[:,0]+shear[0]*z,xyz[:,1]+shear[1]*z,np.full(len(xyz),ground)],axis=1);shadowpts.append(cam.to_px(q));tris.append(tri+off);off+=len(xyz)
  assert drift<4e-6,('double facing transform',frame,facing,drift)
  pts=np.vstack(shadowpts);tri=np.vstack(tris);both=np.vstack(points+[pts]);bounds=[float(both[:,0].min()),float(both[:,1].min()),float(both[:,0].max()),float(both[:,1].max())];assert bounds[0]>margin and bounds[1]>margin and bounds[2]<cam.W-margin and bounds[3]<cam.H-margin,('canvas clipping',frame,facing,bounds)
  # Blender may choose different diagonals for a deformed quad. Preserve the
  # actual evaluated triangle buffer per frame, as the production finisher allows.
  topname='topology_'+hashlib.sha256(tri.tobytes()).hexdigest()[:16]+'.npy'
  if not (O/topname).exists():np.save(O/topname,tri)
  key=f'walk_f{facing}_p{j:02d}';np.savez_compressed(O/(key+'.shadow.npz'),pts32=np.rint(pts*32).astype(np.int32),topology=np.array(topname))
  records.append({'key':key,'phase':j,'native_sample_frame':frame,'facing':facing,'image':key+'.png','raw_mask':key+'_raw_m.png','shadow':key+'.shadow.npz','bounds_px':bounds,'facing_geometry_drift':drift,'slot':(j//2)*8+facing if j%2==0 else None,'x_slot':str((j//2)*8+facing)+'x' if j%2 else None})
 if j%8==0:print('## R98 geometry',j,'/32 x8facings',flush=True)
assert len(records)==256
for passname in ['beauty','mask']:
 active_pass=passname;active_frame=None
 rs.set_view(s,'Standard' if passname=='beauty' else 'Raw','None')
 for i,rec in enumerate(records):
  snapshot(rec['native_sample_frame']);turn(math.radians((3-rec['facing'])*45));dest=O/rec['image' if passname=='beauty' else 'raw_mask'];assert not dest.exists();rs.render_to(dest)
  rec[passname+'_sha256']=c.sha(dest)
  if i%32==0:print('## R98',passname,i,'/256',flush=True)
manifest={'status':'DIAGNOSTIC one-gait sampling; secondary-motion seam unresolved, not installed','source':spec,'camera':cam.info(),'shadow':cfg['shadow'],'mask':cfg['mask'],'lighting':lighting,'team':{'neutral':neutral,'preserved_depth':depth,'regions':team_report,'source_pattern_eligibility_preserved':True},'frames':records,'scope':'Walk only; 16 primary plus16 x-midpoints for each of8native facings. Model/action unchanged. Native render-copy material/face masks and triangle shadow geometry only. No game bank assignment.'}
(O/'frames.json').write_text(json.dumps(manifest,indent=1)+'\n',encoding='utf8');(H/'render_receipt.json').write_text(json.dumps({'source_sha256':spec['sha256'],'raw_manifest':str((O/'frames.json').relative_to(R)),'manifest_sha256':c.sha(O/'frames.json'),'sprite_frames':256,'beauty_mask_images':512,'geometry_bounds_pass':True,'maximum_facing_drift':max(r['facing_geometry_drift'] for r in records),'source_unchanged':c.sha(p)==spec['sha256']},indent=2)+'\n',encoding='utf8');print('## R98 eight-facing walk beauty/mask pilot complete',flush=True)
