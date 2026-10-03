"""Fresh saved-scene static checks; report actual contacts rather than assuming fit."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/saddle_fit_r6'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/varangian_barding_r4'),str(R/'art/tools')]
import model,pattern,gear_kit as gk
record=json.loads((OUT/'manifest.json').read_text());spec=record['contract'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/record['scene'])==record['sha256'] and sha(R/spec['source'])==spec['source_sha256']
error=lambda a,b:max(abs(x-y) for aa,bb in zip(a,b) for x,y in zip(aa,bb))
for n,h in record['protected_geometry'].items():assert pattern.geometry(bpy.data.objects[n])==h,n
for n,s in record['protected_states'].items():
 ob=bpy.data.objects[n];assert error(s['basis'],ob.matrix_basis)<3e-6,n
 assert error(s['parent_inverse'],ob.matrix_parent_inverse)<3e-6,n
 assert (ob.parent.name if ob.parent else None)==s['parent'] and ob.parent_type==s['parent_type'] and ob.parent_bone==s['parent_bone'],n
 assert [list((m.name,m.type,m.show_render,m.show_viewport)) for m in ob.modifiers]==s['modifiers'],n
 assert ob.hide_render==(True if n in record['intentional_hidden'] else s['hide_render']),n
 if ob.type=='MESH':assert [{'link':m.link,'material':m.material.name if m.material else None} for m in ob.material_slots]==s['materials'],n
for kind,attr in [('protected_poses','pose'),('protected_rest_matrices','data')]:
 for oname,bones in record[kind].items():
  for n,m in bones.items():
   b=getattr(bpy.data.objects[oname],attr).bones[n]
   assert error(m,b.matrix_basis if attr=='pose' else b.matrix_local)<3e-6,(oname,n)
blockers=['Kenchoo_Body_CC0_Gaits_PROOF',model.TACK,model.BLANKET,'Cataphract_R6_Curved_Saddle_Seat',
 'Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2',
 'Cataphract_Varangian_Gloved_Hands_R2','Cataphract_Native_Cloth_Cloak_R1']
trees={n:gk.world_bvh(bpy.data.objects[n]) for n in blockers};contacts={};regions={}
old=bpy.data.objects['Cataphract_R3_Full_Croup_Flanks_Tail_Split'];oldgroups=len(old.vertex_groups)
for row in record['regions']:
 ob=bpy.data.objects[row['name']];assert not ob.hide_render
 assert np.array_equal([list(v.co) for v in ob.data.vertices],[list(v.co) for v in old.data.vertices])
 assert [list(p.vertices) for p in ob.data.polygons]==[list(p.vertices) for p in old.data.polygons]
 assert [[(g.group,g.weight) for g in v.groups if g.group<oldgroups] for v in ob.data.vertices]==[[(g.group,g.weight) for g in v.groups] for v in old.data.vertices]
 for a,b in zip(ob.data.uv_layers,old.data.uv_layers):assert np.array_equal([list(u.uv) for u in a.data],[list(u.uv) for u in b.data])
 co,tr=gk.world_mesh(ob);used=np.unique(tr);assert len(used)>1000
 tree=BVHTree.FromPolygons(co.tolist(),tr.tolist(),all_triangles=True)
 contacts[ob.name]={n:len(tree.overlap(t)) for n,t in trees.items()}
 assert contacts[ob.name]['Kenchoo_Body_CC0_Gaits_PROOF']==0,(ob.name,'horse clipping')
 assert contacts[ob.name][model.BLANKET]==0,(ob.name,'blanket/armor clipping')
 low=co[used];low=low[(low[:,2]>.59)&(low[:,2]<.98)]
 assert len(low)>100
 regions[ob.name]={'used_vertices':len(used),'triangles':len(tr),'lower_flank_Y_bounds_m':[float(low[:,1].min()),float(low[:,1].max())]}
body_gap=regions[model.HIND]['lower_flank_Y_bounds_m'][0]-regions[model.FRONT]['lower_flank_Y_bounds_m'][1]
assert 0.10<body_gap<.30,body_gap
blanket=bpy.data.objects[model.BLANKET];cloth=blanket.data.materials[0]
assert cloth['team_colour'] and cloth['equipment_region']=='saddle_blanket_only'
assert cloth.node_tree.nodes.get('R6_Team_Tint')
assert blanket.get('team_colour')==1.0
for n in record['saddle']['new_objects']:
 ob=bpy.data.objects[n];assert len(ob.data.polygons)>30 and not ob.hide_render,(n,len(ob.data.polygons))
 if n!=model.BLANKET:assert not ob.data.materials[0].get('team_colour')
 co,tr=gk.world_mesh(ob);tree=BVHTree.FromPolygons(co.tolist(),tr.tolist(),all_triangles=True)
 contacts[n]={key:len(tree.overlap(t)) for key,t in trees.items() if key!=n}
protected={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name in record['protected_geometry']}
bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']));drifts={}
for n,co in protected.items():
 before=gk.world_mesh(bpy.data.objects[n])[0];assert co.shape==before.shape
 delta=float(abs(co-before).max());assert delta<3e-6,(n,delta);drifts[n]=delta
report={'original_meshes_preserved':len(record['protected_geometry']),'source_unchanged':True,
 'original_rigs_poses_material_assignments_preserved':True,'regions':regions,'lower_flank_gap_m':body_gap,
 'previous_gap_m':.6981948055,'contacts':contacts,'unrelated_visible_meshes':len(drifts),
 'maximum_unrelated_coordinate_drift_m':max(drifts.values()),'team_material_region':'blanket only',
 'coverage':spec['coverage'],'author_review':'pending','installed':False}
assert sha(R/record['scene'])==record['sha256'] and sha(R/spec['source'])==spec['source_sha256']
(OUT/'saved_checks.json').write_text(json.dumps(report,indent=2));print('## saddle fit check report',json.dumps(report),flush=True)
