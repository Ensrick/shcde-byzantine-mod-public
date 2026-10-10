"""Bounded raw-asset hash audit; avoids expanding cape shape keys into JSON."""
import bpy,sys,json,hashlib,array
from pathlib import Path
from mathutils.bvhtree import BVHTree
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
out=Path('C:/CodexArtBackups/lord-varangian/head_fit_r15/v4');source='C:/CodexArtBackups/lord-varangian/idle_cloak_r13/sewn_v2/Lord_Rest_Idle_Soft_R13.blend';candidate=str(out/'Lord_Head_Fit_R15.blend')
def floats(collection,field,n):
 data=array.array('f',[0])*n;collection.foreach_get(field,data);return hashlib.sha256(data.tobytes()).hexdigest()
def snap():
 result={'meshes':{},'materials':{},'actions':{},'rig':{},'images':{}}
 for ob in bpy.data.objects:
  if ob.type!='MESH':continue
  m=ob.data
  weights=[[(ob.vertex_groups[g.group].name,g.weight) for g in v.groups if not ob.vertex_groups[g.group].name.startswith('Lord_R15_')] for v in m.vertices]
  keys={} if not m.shape_keys else {k.name:floats(k.data,'co',len(k.data)*3) for k in m.shape_keys.key_blocks}
  result['meshes'][ob.name]={'coordinates':floats(m.vertices,'co',len(m.vertices)*3),'faces':cp.digest([(list(p.vertices),p.material_index,p.use_smooth) for p in m.polygons]),'uv':{u.name:floats(u.data,'uv',len(u.data)*2) for u in m.uv_layers},'shape_keys':keys,'original_weights':cp.digest(weights),'bindings':[(s.link,s.material.name if s.material else None) for s in ob.material_slots]}
 for mat in bpy.data.materials:
  result['materials'][mat.name]=cp.digest({'nodes':cp.node_tree_payload(mat.node_tree,[]),'diffuse':list(mat.diffuse_color),'metallic':mat.metallic,'roughness':mat.roughness,'custom':{k:cp.plain(mat[k]) for k in mat.keys()}})
 for a in bpy.data.actions:
  result['actions'][a.name]=cp.digest([{'path':f.data_path,'index':f.array_index,'keys':[(list(k.co),k.interpolation,list(k.handle_left),list(k.handle_right)) for k in f.keyframe_points]} for f in cp.action_curves(a)])
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];result['rig']={b.name:{'matrix':cp.matrix(b.matrix_local),'parent':b.parent.name if b.parent else None,'length':b.length} for b in rig.data.bones}
 for im in bpy.data.images:
  result['images'][im.name]={'packed':[hashlib.sha256(bytes(p.packed_file.data)).hexdigest() for p in im.packed_files],'path':bpy.path.abspath(im.filepath),'size':list(im.size)}
 return result

def contacts():
 rows=[]
 for f in [660,750,840]:
  bpy.context.scene.frame_set(f)
  v,t=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);upper=[face for face in t if sum(v[i][2] for i in face)/3>1.455];head=BVHTree.FromPolygons(v,upper,all_triangles=True)
  row={'frame':f,'head_pairs':{}}
  for ob in bpy.context.scene.objects:
   if ob.type=='MESH' and ob.name.startswith('Lord_Helmet') and not ob.hide_render:
    a,b=gk.world_mesh(ob);row['head_pairs'][ob.name]=len(head.overlap(BVHTree.FromPolygons(a,b,all_triangles=True)))
  a,b=gk.world_mesh(bpy.data.objects['Lord_R14_Lamellar_Torso']);armor=BVHTree.FromPolygons(a,b,all_triangles=True);row['coat_pairs']={}
  for name in ('Male_Peasant_Body','Varangian_Armour_Torso'):
   a,b=gk.world_mesh(bpy.data.objects[name]);row['coat_pairs'][name]=len(armor.overlap(BVHTree.FromPolygons(a,b,all_triangles=True)))
  rows.append(row)
 return rows
bpy.ops.wm.open_mainfile(filepath=source);A=snap();red=contacts();print('## Source audited',flush=True)
bpy.ops.wm.open_mainfile(filepath=candidate);B=snap();green=contacts();print('## Candidate audited',flush=True)
for key in ('materials','actions','rig','images'):assert A[key]==B[key],('Protected assets changed',key)
changed=[]
for name in A['meshes']:
 aa,bb=A['meshes'][name],B['meshes'][name]
 fields=[k for k in aa if aa[k]!=bb[k]]
 if fields:changed.append({'mesh':name,'fields':fields})
 assert not fields or name in ('Lord_Helmet_Cylinder.001','Lord_Helmet_Sphere.001') and fields==['coordinates'],(name,fields)
report={'status':'PROPOSED','source_sha256':cp.sha_file(source),'candidate_sha256':cp.sha_file(candidate),'raw_mesh_changes':changed,'original_skin_weights_uvs_topology_keys_materials_images_rest_rig_preserved':True,'all_actions_unchanged':len(A['actions']),'baseline':red,'candidate':green,'coverage':'Three idle poses, raw mesh/UV/key/weight hashes, original material node graphs/custom tags, packed images, action keys/handles and rest rig. Front and side render review. No all-action cloth/contact certification, sprites or installation.'}
(out/'audit_v3.json').write_text(json.dumps(report,indent=2));print('## Audit result',json.dumps(report),flush=True)
