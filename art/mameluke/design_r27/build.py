"""Lower/refit the existing wrap and share an AI woven team shader with sash."""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((H.parent/'design_r26/manifest.json').read_text())
src=Path(base['candidate']);assert sha(src)==base['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
wrap=bpy.data.objects[base['wrap_object']];helmet=bpy.data.objects[base['helmet_object']]
F=Matrix(base['head_frame']);Fi=F.inverted();parent=list(range(len(helmet.data.vertices)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for e in helmet.data.edges:
 a,b=(find(i) for i in e.vertices)
 if a!=b:parent[b]=a
shell={i for i in range(len(parent)) if find(i)==find(0)};assert len(shell)==6177
tree=BVHTree.FromPolygons([Fi@helmet.matrix_world@v.co for v in helmet.data.vertices],[list(p.vertices) for p in helmet.data.polygons if set(p.vertices)<=shell])
inverse=wrap.matrix_world.inverted()@F;delta=-.014;new=[];clearances=[];rim_fallback=[]
for v in wrap.data.vertices:
 q=Fi@wrap.matrix_world@v.co;r=math.hypot(q.x,q.y);d=Vector((q.x/r,q.y/r,0));oldcenter=Vector((0,0,q.z));center=Vector((0,0,q.z+delta))
 oldhit=tree.ray_cast(oldcenter+d*.3,-d,.3)[0];hit=tree.ray_cast(center+d*.3,-d,.3)[0];assert oldhit is not None,v.index
 if hit is None:
  # Cloth may hang below the open metal rim: continue its lowest supported
  # radius, rather than forcing the wrap back up or widening the helmet.
  for step in range(1,16):
   probe=center+Vector((0,0,step*.001));hit=tree.ray_cast(probe+d*.3,-d,.3)[0]
   if hit is not None:rim_fallback.append({'vertex':v.index,'supported_z':probe.z});break
  assert hit is not None,v.index
 gap=r-(oldhit-oldcenter).dot(d);assert .00249<=gap<=.02451
 nr=(hit-center).dot(d)+gap;new.append(inverse@Vector((d.x*nr,d.y*nr,q.z+delta)));clearances.append(gap)
for v,p in zip(wrap.data.vertices,new):v.co=p
wrap.data.update()
sash=bpy.data.objects['Mameluke_Fitted_Tapered_Sash_R4'];old=sash.material_slots[0].material;assert old==wrap.material_slots[0].material
old.use_fake_user=True
mat=old.copy();mat.name='Mameluke_AI_Deep_Woven_Team_Cloth_R27';mat['team_colour']=True;mat['source_texture']='AI neutral woven linen/wool R27; shared sash/turban'
for ob in (sash,wrap):ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=mat
nt=mat.node_tree;nodes=nt.nodes;links=nt.links;bs=nodes['Principled BSDF']
def node(kind,name):
 n=nodes.new(kind);n.name=name;n.label=name;return n
coords=node('ShaderNodeTexCoord','Local cloth coordinates R27');mapping=node('ShaderNodeMapping','Cloth tile 80mm R27');mapping.inputs['Scale'].default_value=(12.5,12.5,12.5);links.new(coords.outputs['Object'],mapping.inputs['Vector'])
tex=node('ShaderNodeTexImage','AI woven cloth R27');im=bpy.data.images.load(str(H/'textures/ai_woven_cloth_r27.png'),check_existing=False);im.name='AI_Woven_Cloth_R27';im.colorspace_settings.name='Non-Color';im.pack();tex.image=im;tex.projection='BOX';tex.projection_blend=.18;tex.extension='REPEAT';links.new(mapping.outputs['Vector'],tex.inputs['Vector'])
bw=node('ShaderNodeRGBToBW','Neutral cloth luminance R27');links.new(tex.outputs['Color'],bw.inputs[0])
albedo=node('ShaderNodeMapRange','Woven albedo variation R27');albedo.clamp=True;albedo.inputs['From Min'].default_value=.05;albedo.inputs['From Max'].default_value=.43;albedo.inputs['To Min'].default_value=.58;albedo.inputs['To Max'].default_value=.96;links.new(bw.outputs[0],albedo.inputs['Value'])
sat=node('ShaderNodeHueSaturation','Deep saturated team tint R27');sat.inputs['Saturation'].default_value=1.32;sat.inputs['Value'].default_value=.83;links.new(nodes['Sash team depth R23'].outputs[0],sat.inputs['Color'])
multiply=node('ShaderNodeMixRGB','Team tint times AI weave R27');multiply.blend_type='MULTIPLY';multiply.inputs[0].default_value=1;links.new(sat.outputs[0],multiply.inputs[1]);links.new(albedo.outputs[0],multiply.inputs[2]);links.new(multiply.outputs[0],bs.inputs['Base Color'])
rough=node('ShaderNodeMapRange','Dry cloth roughness R27');rough.inputs['From Min'].default_value=.05;rough.inputs['From Max'].default_value=.43;rough.inputs['To Min'].default_value=.94;rough.inputs['To Max'].default_value=.80;rough.clamp=True;links.new(bw.outputs[0],rough.inputs['Value']);links.new(rough.outputs[0],bs.inputs['Roughness'])
bs.inputs['Metallic'].default_value=0;bs.inputs['Specular IOR Level'].default_value=.09;bs.inputs['Sheen Weight'].default_value=0
bump=node('ShaderNodeBump','AI yarn relief R27');bump.inputs['Strength'].default_value=.32;bump.inputs['Distance'].default_value=.00045;links.new(bw.outputs[0],bump.inputs['Height']);links.new(nodes['Bump.001'].outputs['Normal'],bump.inputs['Normal']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
dest=Path('D:/CodexArt/shcde-mameluke-design/design_r27/Mameluke_Lowered_Turban_AI_Woven_Team_Cloth_R27.blend');dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'source':str(src),'source_sha256':sha(src),'candidate':str(dest),'candidate_sha256':sha(dest),'wrap_object':wrap.name,'sash_object':sash.name,'helmet_object':helmet.name,'head_frame':base['head_frame'],'lowering_m':delta,'head_local_band_z':[.126,.216],'minimum_radial_crown_clearance_m':min(clearances),'below_open_rim_vertices':len(rim_fallback),'open_rim_fit':'At unsupported heights, continue the lowest metal rim radius found within 15mm above; eyes/head tested separately.','original_material':old.name,'changed_material':mat.name,'team_color_node':'SHCDE_Team_Color','texture':str(H/'textures/ai_woven_cloth_r27.png'),'texture_sha256':sha(H/'textures/ai_woven_cloth_r27.png'),'texture_packed':True,'texture_mapping':'Per-object local coordinates, box projection; 80mm tile, not a shared world empty','cloth_specular_ior_level':.09,'team_saturation':1.32,'team_value_factor':.83,'review_directory':'D:/CodexArt/shcde-mameluke-design/design_r27/review','scope':'Only existing wrap positions/refit and copied shared sash/turban shader. All other meshes, materials, head/liner masks, rig poses and transforms protected.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R27 saved',m['candidate_sha256'],flush=True)
