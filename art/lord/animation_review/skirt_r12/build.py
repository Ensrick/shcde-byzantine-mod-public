"""Bind a private donor-skirt copy to original pelvis and upper-leg anatomy."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;OUT=ROOT/MODE;OUT.mkdir(exist_ok=True)
source=json.loads((ROOT/'inspection.json').read_text());assert sha(bpy.data.filepath)==source['source_sha256']
protected=snapshot();original=bpy.data.objects['Lord_R25_AsImported_Donor_Skirt'];old=np.load(ROOT/'source_surfaces.npz')['original_carry_skirt']
anatomy=json.loads((ROOT.parent/'combat_r10/source_inspection.json').read_text());assert anatomy['source_sha256']=='d8ce0e59afe9d8c37e8c1439543ad26d75d61900af532ef98e3ba058c24057eb'
assert sha(ROOT.parent/'carry_r9/translation/Lord_R9_Lowered_Carry.blend')==anatomy['source_sha256']
obj=original.copy();obj.data=original.data.copy();obj.name='Lord_R12_Articulated_Lamellar_Skirt';bpy.context.scene.collection.objects.link(obj)
obj.matrix_world=Matrix.Identity(4);obj.parent=None;obj.hide_viewport=obj.hide_render=False
names=['pelvis','thigh_l','thigh_r'];groups={n:obj.vertex_groups.new(name=n) for n in names}
M={n:np.array(Matrix(anatomy['bones'][n]['pose'])@rig.data.bones[n].matrix_local.inverted()) for n in names}
attribute=obj.data.attributes.new('Lord_R12_Preheight_Bind','FLOAT_VECTOR','POINT');weights=[]
header=[]
for i,point in enumerate(old):
 x,y,z=point
 t=float(np.clip((1.02-z)/.22,0,1));t=t*t*(3-2*t)
 side=float(np.clip((x+.022)/.044,0,1));side=side*side*(3-2*side)
 w={'pelvis':1-t,'thigh_l':t*side,'thigh_r':t*(1-side)}
 if t==0:header.append(i)
 for n,weight_part in w.items():
  if weight_part>1e-8:groups[n].add([i],weight_part,'REPLACE')
 T=sum((M[n]*w[n] for n in names),np.zeros((4,4)))
 pre=rig.matrix_world.inverted()@bindings.inverse_height(Vector(point))
 attribute.data[i].vector=rig.matrix_world@Vector(np.linalg.solve(T,np.r_[pre,1])[:3])
 weights.append(w)
assert len(header)>100 and all(abs(sum(w.values())-1)<1e-7 for w in weights)
ng=bpy.data.node_groups.new('Lord R12 | donor-skirt calibrated bind','GeometryNodeTree')
ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
ns=ng.nodes;lk=ng.links;inp=ns.new('NodeGroupInput');out=ns.new('NodeGroupOutput');setpos=ns.new('GeometryNodeSetPosition');a=ns.new('GeometryNodeInputNamedAttribute');a.data_type='FLOAT_VECTOR';a.inputs['Name'].default_value=attribute.name
lk.new(inp.outputs['Geometry'],setpos.inputs['Geometry']);lk.new(a.outputs['Attribute'],setpos.inputs['Position']);lk.new(setpos.outputs['Geometry'],out.inputs['Geometry'])
mod=obj.modifiers.new('R12 | original fitted skirt bind','NODES');mod.node_group=ng
arm=obj.modifiers.new('R12 | native pelvis and thigh articulation','ARMATURE');arm.object=rig;arm.use_deform_preserve_volume=False
bindings.add_height(obj);bpy.context.view_layer.update()
original.hide_render=original.hide_viewport=True
co,tris=gk.world_mesh(obj)
contacts={n:len(gk.world_bvh(obj).overlap(gk.world_bvh(bpy.data.objects[n]))) for n in ['Male_Peasant_Legs','Male_Peasant_Body','Lord_Varangian_BootGreave_L','Lord_Varangian_BootGreave_R']}
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert acts()==protected['actions'] and joints()==protected['joints']
obj['anatomy_role']='lamellar skirt: pelvis waist, thigh-following lower panels';obj['source_object']=original.name
obj['source_author']='ghostnoface';obj['source_license']='CC BY 4.0';obj['binding_source']='R9 original carry fitted skirt and Quaternius rest rig'
target=OUT/'Lord_R12_Articulated_Skirt.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
report={'source_sha256':source['source_sha256'],'candidate_sha256':sha(target),'protected':protected,'object':obj.name,'original_object':original.name,
 'vertices':len(obj.data.vertices),'faces':len(obj.data.polygons),'waist_vertices':header,'weights':weights,'bind_attribute':attribute.name,
 'display_hash':geo(obj),'material_assignments':[m.name for m in obj.data.materials],'source_carry_world':source['source_world_matrix'],
 'selected_surface_crossings':contacts,'source_anatomy_sha256':sha(ROOT.parent/'combat_r10/source_inspection.json'),
 'scripts_sha256':{str(p):sha(p) for p in [F,Path(bindings.__file__),Path(gk.__file__)]},'author_review':'pending','status':'native binding prototype; fresh motion/contact/visual tests pending'}
(OUT/'manifest.json').write_text(json.dumps(report,indent=2))
print('## Native skirt binding',json.dumps({k:report[k] for k in ['candidate_sha256','vertices','faces','selected_surface_crossings']}),flush=True)
