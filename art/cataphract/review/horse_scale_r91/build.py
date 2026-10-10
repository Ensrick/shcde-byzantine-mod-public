"""Scale-outfit horse metal only; actual original rider PBR crop and shader."""
from pathlib import Path
import bpy,sys,json,numpy as np,hashlib
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
contract=json.loads((H/'contract.json').read_text());parent=json.loads((R/'art/cataphract/review/cape_restore_r90/scene_receipt.json').read_text());p=R/contract['source_scene'];assert c.sha(p)==contract['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
meshes=dict(parent['original_mesh_hashes']);meshes.update(parent['new_mesh_hashes']);states=dict(parent['original_states']);states.update(parent['new_states']);materials=parent['original_material_hashes'];rigs=parent['original_rig_hashes']
texture=json.loads((H/'texture_receipt.json').read_text());box=texture['crop_pixels_top_left']
for row in texture['tiles'].values():assert c.sha(R/row['path'])==row['sha256']
# Calibrate selected scales against the actual fitted human-authored armor UV triangles.
torso=bpy.data.objects['Cataphract_R83_Full_Original_Torso'];e=torso.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();uvlayer=me.uv_layers.active
uv=np.array([[list(uvlayer.data[k].uv) for k in tri.loops] for tri in me.loop_triangles]);ids=np.array([list(t.vertices) for t in me.loop_triangles]);co=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear()
a=uv[:,0];v0=uv[:,1]-a;v1=uv[:,2]-a;den=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1];safe=np.abs(den)>1e-12
def at(x,y):
 d=np.array((x/4096,1-y/4096))-a;u=np.divide(d[:,0]*v1[:,1]-d[:,1]*v1[:,0],den,out=np.full(len(den),-1.),where=safe);v=np.divide(v0[:,0]*d[:,1]-v0[:,1]*d[:,0],den,out=np.full(len(den),-1.),where=safe);hit=np.where(safe&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001))[0];assert len(hit)>0,('Scale UV ray missed',x,y);k=hit[0];return co[ids[k,0]]*(1-u[k]-v[k])+co[ids[k,1]]*u[k]+co[ids[k,2]]*v[k]
x0,y0,x1,y1=box;across=np.array([at(x,(y0+y1)/2) for x in np.linspace(x0+.5,x1-.5,129)]);vertical=np.array([at((x0+x1)/2,y) for y in np.linspace(y0+.5,y1-.5,129)])
width=float(np.linalg.norm(np.diff(across,axis=0),axis=1).sum());height=float(np.linalg.norm(np.diff(vertical,axis=0),axis=1).sum());assert .05<width<.4 and .015<height<.25,(width,height)
oldcal=json.loads((R/'art/cataphract/review/varangian_barding_r4/manifest.json').read_text())['calibration'];ratio=np.array((oldcal['tile_width_m']/width,oldcal['tile_height_m']/height,1.))
base=torso.material_slots[0].material;assert base.name.startswith('Cataphract_R88_Dark_Steel_');copies={};changes=[]
targets=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R8_Fitted_Throat_Neck_Armor','Cataphract_R9_Joined_Poll_Face_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure']
for name in targets:
 ob=bpy.data.objects[name];assert not ob.hide_render and len(ob.data.polygons)>400
 for slot in ob.material_slots:
  old=slot.material;assert old.name.startswith('Cataphract_Varangian_Steel_Lamellae_R4_')
  if old.name not in copies:
   oldscale=old.node_tree.nodes['Source calibrated plate repeats'];oldUV=next(n.uv_map for n in old.node_tree.nodes if n.type=='UVMAP');repeat=np.array(oldscale.inputs[1].default_value)*ratio
   mat=base.copy();mat.name='Cataphract_R91_Matching_Scale_'+old.name.rsplit('_',1)[-1];nt=mat.node_tree;mapnode=nt.nodes.new('ShaderNodeUVMap');mapnode.uv_map=oldUV;mapnode.name='R91 Existing horse armor UV';scale=nt.nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=repeat;scale.name='R91 Physical rider scale repeats';nt.links.new(mapnode.outputs['UV'],scale.inputs[0]);kinds=[]
   for node in nt.nodes:
    if node.type=='TEX_IMAGE':
     kind=next((k for k in texture['tiles'] if k in node.image.name.lower()),None);assert kind,node.image.name;im=bpy.data.images.load(str(R/texture['tiles'][kind]['path']),check_existing=True);im.name='Original_Rider_Scale_R91_'+kind;im.colorspace_settings.name='sRGB' if kind=='albedo' else 'Non-Color';im.pack();node.image=im;node.extension='REPEAT';nt.links.new(scale.outputs['Vector'],node.inputs['Vector']);kinds.append(kind)
    if node.type=='NORMAL_MAP':node.uv_map=oldUV
   assert set(kinds)==set(texture['tiles']);mat['team_colour']=False;mat['horse_armor_variant']='scale-r91';mat['texture_source']='Original Nordwar fantasy scale armor PBR crop; exact R88 metal tone graph';copies[old.name]=mat
   changes.append({'source_material':old.name,'derived_material':mat.name,'uv_map':oldUV,'original_repeat':list(oldscale.inputs[1].default_value),'new_repeat':repeat.tolist(),'base_rider_material':base.name,'tone_graph':'Exact original R88 saturation0.12/value0.62/roughness0.35-0.58, normal/wear maps cropped unchanged'})
  slot.material=copies[old.name]
dest=W/'Cataphract_Matching_Scale_Horse_R91.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
newstates={n:c.state(bpy.data.objects[n]) for n in targets}
receipt={'status':'PROPOSED scale-outfit horse material review','source_scene':contract['source_scene'],'source_sha256':contract['source_sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':c.sha(dest),'changed_objects':targets,'changes':changes,'calibration':{'scale_tile_width_m':width,'scale_tile_height_m':height,'method':'129 samples through original cropped PBR patch mapped barycentrically onto current evaluated rider torso UVs; reuse original horse metric UV repeat ratios'},'original_mesh_hashes':meshes,'original_states':states,'original_material_hashes':materials,'original_rig_hashes':rigs,'new_states':newstates,'new_material_hashes':{m.name:c.material_hash(m) for m in copies.values()},'texture_receipt':texture,'scope':'Static scale outfit only. Original lamellar file and approved R90 cape/clasp protected; animation/export/game remain open.'}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print('## R91 saved',width,height,changes,flush=True)
