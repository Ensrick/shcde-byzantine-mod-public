"""Smaller almond face and tapered tip, preserving actual arm pad and straps."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_pointed_r27';OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
catalog=json.loads((R/'art/cataphract/shields/catalog.json').read_text());anchor=np.array([.4332,-.0063,.2927]);scale=.90;variants=[];checks=[]
original_files={v['library']:v['library_sha256'] for v in catalog['entries']}
def structural(o):
 m=o.data
 return c.digest({'edges':[list(e.vertices) for e in m.edges],'faces':[list(p.vertices) for p in m.polygons],'uv':{u.name:[list(x.uv) for x in u.data] for u in m.uv_layers},'materials':[p.material_index for p in m.polygons],'weights':[[[g.group,g.weight] for g in v.groups] for v in m.vertices]})
def transform(p,low,high):
 q=anchor+(np.array(p)-anchor)*[scale,1,scale];floor=anchor[2]+(low-anchor[2])*scale;start=floor+(high-low)*scale*.25
 t=max(0,min(1,(start-q[2])/(start-floor)));g=1-.90*t*t;dg=1.8*t/(start-floor) if 0<t<1 else 0
 j=np.array([[scale*g,0,(q[0]-anchor[0])*dg*scale],[0,1,0],[0,0,scale]])
 q[0]=anchor[0]+(q[0]-anchor[0])*g
 return q,j
for v in catalog['entries']:
 if v['shape']!='almond_kite':continue
 source=R/v['library'];assert c.sha(source)==v['library_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
 objects={r:bpy.data.objects[n] for r,n in v['objects'].items()};board=objects['board'];paint=objects['paint']
 assert all(np.max(np.abs(np.array(o.matrix_basis)-np.eye(4)))<1e-6 for o in [board,paint])
 protected={i for p in board.data.polygons if p.material_index in [4,5] for i in p.vertices}
 selected={i for p in board.data.polygons if p.material_index in [0,1,2,3] for i in p.vertices};assert not protected&selected and len(protected)>100 and len(selected)>100
 faceids={i for p in board.data.polygons if p.material_index==1 for i in p.vertices};co=np.array([x.co[:] for x in board.data.vertices]);low=float(co[list(faceids),2].min());high=float(co[list(faceids),2].max())
 snapshots={r:structural(objects[r]) for r in ['board','paint']};states={r:c.state(o) for r,o in objects.items()};moved={}
 for role,ids in [('board',selected),('paint',set(range(len(paint.data.vertices))))]:
  o=objects[role];m=o.data;old=np.array([x.co[:] for x in m.vertices]);normals=[Vector(x.vector) for x in m.corner_normals];jac={}
  for i in ids:
   p,j=transform(old[i],low,high);m.vertices[i].co=p.tolist();jac[i]=j
  for i,loop in enumerate(m.loops):
   if loop.vertex_index in jac:normals[i]=Vector((np.linalg.inv(jac[loop.vertex_index]).T@np.array(normals[i])).tolist()).normalized()
  m.update();m.normals_split_custom_set(normals);m.update();assert structural(o)==snapshots[role]
  moved[role]=sum((m.vertices[i].co-Vector(old[i])).length>1e-9 for i in ids)
  assert moved[role]>100 and np.isfinite(np.array([x.vector[:] for x in m.corner_normals])).all()
 protected_drift=max((board.data.vertices[i].co-Vector(co[i])).length for i in protected);assert protected_drift==0
 # Existing circular boss-mark repairs read object coordinates. Invert only
 # our affine size change before those existing nodes, keeping the original UV
 # samples/texture bytes and repair footprint attached to the same painted spot.
 adapted=[]
 for mat in {s.material for o in [board,paint] for s in o.material_slots if s.material}:
  if not mat.use_nodes:continue
  nt=mat.node_tree
  for node in list(nt.nodes):
   if node.type!='TEX_COORD' or node.object is None:continue
   links=[l for l in nt.links if l.from_node==node and l.from_socket.name=='Object'];dest=[l.to_socket for l in links]
   if not dest:continue
   sub=nt.nodes.new('ShaderNodeVectorMath');sub.name='R27_Size_Anchor_Subtract';sub.operation='SUBTRACT';sub.inputs[1].default_value=anchor.tolist();nt.links.new(node.outputs['Object'],sub.inputs[0])
   mul=nt.nodes.new('ShaderNodeVectorMath');mul.name='R27_Inverse_Face_Size';mul.operation='MULTIPLY';mul.inputs[1].default_value=(1/scale,1,1/scale);nt.links.new(sub.outputs['Vector'],mul.inputs[0])
   add=nt.nodes.new('ShaderNodeVectorMath');add.name='R27_Size_Anchor_Restore';add.operation='ADD';add.inputs[1].default_value=anchor.tolist();nt.links.new(mul.outputs['Vector'],add.inputs[0])
   for socket in dest:nt.links.new(add.outputs['Vector'],socket)
   adapted.append(mat.name)
 for role,o in objects.items():assert c.state(o)==states[role]
 dest=OUT/'_work'/f"{v['key'].split('/')[1]}.blend";dest.parent.mkdir(exist_ok=True);bpy.data.libraries.write(str(dest),set(objects.values()),fake_user=True,compress=True)
 after=np.array([board.data.vertices[i].co[:] for i in faceids]);before=co[list(faceids)];newheight=float(np.ptp(after[:,2]));newwidth=float(np.ptp(after[:,0]));assert abs(newheight/float(np.ptp(before[:,2]))-scale)<1e-6
 variants.append({'key':v['key'],'objects':v['objects'],'library':str(dest.relative_to(R)),'library_sha256':c.sha(dest),'source_library':v['library'],'source_library_sha256':v['library_sha256'],'boss_removed':v['boss_removed']})
 checks.append({'key':v['key'],'selected_board_vertices':len(selected),'protected_grip_vertices':len(protected),'moved_vertices':moved,'protected_grip_drift_m':protected_drift,'face_width_before_after_m':[float(np.ptp(before[:,0])),newwidth],'face_height_before_after_m':[float(np.ptp(before[:,2])),newheight],'lower_5_percent_width_before_after_m':[float(np.ptp(before[before[:,2]<low+.05*(high-low),0])),float(np.ptp(after[after[:,2]<after[:,2].min()+.05*newheight,0]))],'uv_topology_material_indices_weights_preserved':True,'object_transforms_preserved':True,'custom_normals_transformed_by_local_jacobian':True,'boss_mark_coordinate_adapters':adapted,'team_mask_flags_unchanged':True})
 assert c.sha(source)==v['library_sha256'];print('## pointed kite saved',v['key'],flush=True)
assert len(variants)==7 and all(c.sha(R/p)==h for p,h in original_files.items())
(OUT/'manifest.json').write_text(json.dumps({'face_scale':scale,'anchor':anchor.tolist(),'tip_region_fraction':.25,'tip_width_factor_at_bottom':.10,'variants':variants,'author_review':'pending smaller almond kite shape review','installed':False,'scope':'Almond face/rim/boss and matching paint only; grip/pad/straps fixed, original libraries untouched.'},indent=2))
(OUT/'saved_checks.json').write_text(json.dumps({'variants':checks,'coverage':'Static geometry/attachment and source preservation; not complete-action clearance.'},indent=2))
