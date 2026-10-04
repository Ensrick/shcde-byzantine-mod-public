"""Fit the downloaded open turban ring to the protected helmet crown."""
import bpy,json,hashlib,sys,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools')];import gear_kit as gk
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();base=json.loads((H.parent/'design_r23/manifest.json').read_text());src=Path(base['candidate']);assert sha(src)==base['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
F=Matrix(json.loads((H/'target_probe.json').read_text())['head_matrix']);Fi=F.inverted();helmet=bpy.data.objects['Mameluke_Lower_Helmet_R14'];parent=list(range(len(helmet.data.vertices)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for e in helmet.data.edges:
 a,b=(find(i) for i in e.vertices)
 if a!=b:parent[b]=a
shell={i for i in range(len(parent)) if find(i)==find(0)};assert len(shell)==6177
verts=[Fi@helmet.matrix_world@v.co for v in helmet.data.vertices];polys=[list(p.vertices) for p in helmet.data.polygons if set(p.vertices)<=shell];tree=BVHTree.FromPolygons(verts,polys)
before=set(bpy.data.objects);donor=Path(json.loads((H/'donor_probe.json').read_text())['source']);assert sha(donor)==json.loads((H/'donor_probe.json').read_text())['sha256'];bpy.ops.import_scene.fbx(filepath=str(donor));added=[o for o in bpy.data.objects if o not in before];wrap=next(o for o in added if o.type=='MESH');assert len(wrap.data.vertices)==52992 and len(wrap.data.polygons)==52992
co=np.array([wrap.matrix_world@v.co for v in wrap.data.vertices]);lo=co.min(0);hi=co.max(0);center=(lo+hi)/2;x=co[:,0]-center[0];y=co[:,1]-center[1];rad=np.sqrt(x*x+y*y);theta=np.arctan2(y,x);bins=144;bucket=((theta+math.pi)/(2*math.pi)*bins).astype(int)%bins;inner=np.array([rad[bucket==i].min() for i in range(bins)]);outer=np.array([rad[bucket==i].max() for i in range(bins)]);assert np.all(outer-inner>.02)
zmin=.140;height=.072;radial_width=.036;clearance=.0025;new=[];miss=[];seat=[]
for i,(r,a) in enumerate(zip(rad,theta)):
 z=zmin+(co[i,2]-lo[2])/(hi[2]-lo[2])*height;direction=Vector((math.cos(a),math.sin(a),0));origin=Vector((0,0,z));hit,normal,face,d=tree.ray_cast(origin+direction*.3,-direction,.3)
 if hit is None:miss.append(i);continue
 crown_radius=(hit-origin).dot(direction);fraction=(r-inner[bucket[i]])/(outer[bucket[i]]-inner[bucket[i]]);nr=crown_radius+clearance+fraction*radial_width;new.append((direction.x*nr,direction.y*nr,z));seat.append(nr-crown_radius)
assert not miss,('Crown seating rays miss',len(miss));assert len(new)==len(wrap.data.vertices)
wrap.parent=None;wrap.matrix_world=F;wrap.name='Mameluke_Folded_Helmet_Rim_Wrap_R24'
for v,p in zip(wrap.data.vertices,new):v.co=p
wrap.data.update();world=wrap.matrix_world.copy();wrap.parent=helmet.parent;wrap.parent_type='BONE';wrap.parent_bone=helmet.parent_bone;wrap.matrix_world=world;bpy.context.view_layer.update();assert gk.matrix_error(wrap.matrix_world,world)<1e-6
for o in added:
 if o!=wrap:bpy.data.objects.remove(o,do_unlink=True)
mat=bpy.data.materials.new('Mameluke_Ivory_Woven_Helmet_Wrap_R24');mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(.64,.58,.46,1);bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.89;bs.inputs['Specular IOR Level'].default_value=.25;noise=nt.nodes.new('ShaderNodeTexNoise');noise.name='Fine cloth weave';noise.inputs['Scale'].default_value=650;noise.inputs['Detail'].default_value=2;bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.00012;nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal']);wrap.data.materials.clear();wrap.data.materials.append(mat)
for p in wrap.data.polygons:p.material_index=0;p.use_smooth=True
dest=Path('D:/CodexArt/shcde-mameluke-design/design_r24/Mameluke_Helmet_Rim_Turban_R24.blend');dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
record={'source':str(src),'source_sha256':base['candidate_sha256'],'candidate':str(dest),'candidate_sha256':sha(dest),'added_object':wrap.name,'added_material':mat.name,'donor':str(donor),'donor_sha256':sha(donor),'donor_archive':'C:/Users/danjo/Downloads/turban.zip','donor_archive_sha256':sha(Path('C:/Users/danjo/Downloads/turban.zip')),'donor_license':'Not embedded in zip; author/source/license identification pending; local design preview only','vertices':len(wrap.data.vertices),'faces':len(wrap.data.polygons),'head_frame':list(map(list,F)),'crown_component_vertices':len(shell),'seat_ray_misses':len(miss),'head_local_band_z':[zmin,zmin+height],'radial_cloth_width_m':radial_width,'minimum_crown_vertex_clearance_m':min(seat),'maximum_crown_vertex_clearance_m':max(seat),'parent':wrap.parent.name,'parent_bone':wrap.parent_bone,'scope':'Added donor folded cloth ring only; protected R23 model/materials/poses unchanged. Ivory matte cloth, helmet crown and nasal retained. Static review pending; no sprites/deployment.'}
(H/'manifest.json').write_text(json.dumps(record,indent=2));print('## R24 saved',json.dumps(record),flush=True)
