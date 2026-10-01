"""Add simple cuirass shoulder bridges and soften the existing buckle corners."""
import sys,json,hashlib,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'actions'),str(HERE.parent/'gear'),str(HERE.parent.parent/'shared_humanoid')]
import b1_common as b1,b2_common as b2,b3_common,beard_variant,buckle_replacement
BUCKLE='Shared_Humanoid_Rectangular_Buckle'
NEW=['Hoplite_Shoulder_Cover_L','Hoplite_Shoulder_Cover_R']
ROWS,COLS=33,9

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def sampler(obj,rig):
 obj.data.calc_loop_triangles();trans=rig.matrix_world.inverted()@obj.matrix_world
 points=[trans@v.co for v in obj.data.vertices]
 tris=[tuple(t.vertices) for t in obj.data.loop_triangles if obj.name!='Male_Peasant_Body' or t.material_index==1]
 tree=BVHTree.FromPolygons(points,tris,all_triangles=True)
 names={g.index:g.name for g in obj.vertex_groups}
 def at(hit,i):
  ids=tris[i];a,b,c=[points[v] for v in ids];v0=b-a;v1=c-a;v2=hit-a
  d00=v0.dot(v0);d01=v0.dot(v1);d11=v1.dot(v1);d20=v2.dot(v0);d21=v2.dot(v1);den=d00*d11-d01*d01
  assert abs(den)>1e-15
  v=(d11*d20-d01*d21)/den;w=(d00*d21-d01*d20)/den;bary=[1-v-w,v,w]
  weights={}
  for vertex,f in zip(ids,bary):
   for g in obj.data.vertices[vertex].groups:weights[names[g.group]]=weights.get(names[g.group],0)+max(0,f)*g.weight
  weights=dict(sorted(weights.items(),key=lambda x:x[1],reverse=True)[:4]);total=sum(weights.values());assert total>.5
  weights={n:w/total for n,w in weights.items() if w>1e-7}
  return weights,{'object':obj.name,'triangle_vertices':list(ids),'barycentric':bary}
 return tree,at

def round_buckle(obj):
 oldmesh=buckle_replacement._new_buckle_mesh()
 old=np.array([list(v.co)+[1] for v in oldmesh.vertices]);existing=np.array([list(v.co) for v in obj.data.vertices])
 assert old.shape==(88,4) and existing.shape==(88,3)
 affine=np.linalg.lstsq(old,existing,rcond=None)[0];error=float(np.max(np.abs(old@affine-existing)));assert error<2e-6
 bpy.data.meshes.remove(oldmesh)
 obj.data=obj.data.copy();changed=[]
 for offset,(hw,hh,r,y) in enumerate([(.052,.028,.015,-.131),(.039,.016,.009,-.131),(.052,.028,.015,-.115),(.039,.016,.009,-.115)]):
  ring=buckle_replacement._rounded_rectangle(hw,hh,r,steps=4)
  for i,(x,z) in enumerate(ring):
   index=offset*20+i;co=np.array([x,y,1.075+z,1])@affine
   if (Vector(co)-obj.data.vertices[index].co).length>1e-7:changed.append(index)
   obj.data.vertices[index].co=co
 obj.data.update()
 assert np.array_equal(existing[80:],np.array([list(v.co) for v in obj.data.vertices][80:]))
 return {'outer_corner_radius_before_m':.007,'outer_corner_radius_after_m':.015,'inner_corner_radius_before_m':.004,'inner_corner_radius_after_m':.009,'affine_fit_max_error_m':error,'changed_frame_vertex_ids':changed,'pin_vertex_ids_unchanged':list(range(80,88)),'affine_source_to_current':affine.tolist()}

def cover(side,rig,sources,armor):
 sign=1 if side=='L' else -1
 positions=[];normals=[];weights=[];support=[]
 for row in range(ROWS):
  t=row/(ROWS-1);theta=math.radians(8+164*t);bulge=math.sin(math.pi*t)**.75
  inner=.105+.043*bulge;outer=.165+.080*bulge
  direction=Vector((0,-math.cos(theta),math.sin(theta)))
  for col in range(COLS):
   u=col/(COLS-1);x=sign*(inner+(outer-inner)*u)
   center=Vector((x,0,1.245));origin=center+direction*.70
   hits=[]
   for source_name,(tree,at) in sources.items():
    if row in (0,ROWS-1) and source_name!='Byzantine_Quilted_Cuirass':continue
    hit,n,i,d=tree.ray_cast(origin,-direction,1.0)
    if hit is not None:hits.append((d,source_name,hit,n,i,at))
   assert hits,('Missing shoulder surface',side,row,col)
   d,source_name,hit,n,i,at=min(hits,key=lambda x:x[0]);n.normalize()
   if n.dot(direction)<0:n=-n
   w,ref=at(hit,i)
   positions.append(hit+n*.005);normals.append(n);weights.append(w);support.append(ref)
 vertices=[tuple(v) for v in positions]+[tuple(v+n*.0065) for v,n in zip(positions,normals)]
 size=ROWS*COLS;faces=[];slots=[]
 for row in range(ROWS-1):
  for col in range(COLS-1):
   a=row*COLS+col;b=a+1;c=a+COLS+1;d=a+COLS
   quad=(a,b,c,d) if sign==1 else (d,c,b,a)
   faces.append(tuple(i+size for i in quad));slots.append(1 if col in (0,COLS-2) else 0)
   faces.append(tuple(reversed(quad)));slots.append(0)
 edge=[*range(COLS),*[r*COLS+COLS-1 for r in range(1,ROWS)],*range(size-2,size-COLS-1,-1),*[r*COLS for r in range(ROWS-2,0,-1)]]
 for a,b in zip(edge,edge[1:]+edge[:1]):
  face=(a,b,b+size,a+size)
  faces.append(face if sign==1 else tuple(reversed(face)));slots.append(1)
 mesh=bpy.data.meshes.new('Shoulder_cover_'+side);mesh.from_pydata(vertices,[],faces);mesh.update();assert not mesh.validate()
 obj=bpy.data.objects.new('Hoplite_Shoulder_Cover_'+side,mesh);bpy.context.scene.collection.objects.link(obj)
 obj.parent=rig;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
 for mat in armor.data.materials:mesh.materials.append(mat)
 uv=mesh.uv_layers.new(name='Shoulder_Leather_UV')
 for f,slot in zip(mesh.polygons,slots):
  f.material_index=slot;f.use_smooth=True
  for li in f.loop_indices:
   k=mesh.loops[li].vertex_index%size;r,c=divmod(k,COLS);uv.data[li].uv=(c/(COLS-1),r/(ROWS-1)*2.)
 for i,w in enumerate(weights):
  for name,value in w.items():(obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)).add([i,i+size],value,'REPLACE')
 mod=obj.modifiers.new('Follow original fitted garment','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=False
 # Keep the broad panel fitted to the evaluated cloth as the shoulder rotates.
 # Ends remain fixed to the cuirass; no source mesh or pose is edited.
 for layer,name,gap in [(0,'Shoulder_inner_fit',.005),(1,'Shoulder_outer_fit',.0115)]:
  group=obj.vertex_groups.new(name=name)
  for row in range(1,ROWS-1):
   blend=min(1.,row/2.,(ROWS-1-row)/2.)
   ids=[layer*size+row*COLS+c for c in range(COLS)];group.add(ids,blend,'REPLACE')
  wrap=obj.modifiers.new(name,'SHRINKWRAP');wrap.target=bpy.data.objects['Male_Peasant_Body'];wrap.wrap_method='NEAREST_SURFACEPOINT';wrap.wrap_mode='ABOVE_SURFACE';wrap.offset=gap;wrap.vertex_group=group.name
 obj['anatomy_role']='Simple leather shoulder bridge between original chest and back armor'
 return {'object':obj.name,'vertices':len(vertices),'faces':len(faces),'rows':ROWS,'columns':COLS,'bottom_surface_gap_m':.005,'thickness_m':.0065,'support':support,'endpoint_vertices':[i for row in [0,ROWS-1] for i in range(row*COLS,(row+1)*COLS)]}

def main():
 contract=json.loads((HERE/'edit_contract.json').read_text());base=Path(contract['source'])
 assert Path(bpy.data.filepath).resolve()==base.resolve() and sha(base)==contract['source_sha256']
 originals=list(bpy.data.objects);protected=[o for o in originals if o.name!=BUCKLE];digest=beard_variant.protected_digest(protected)
 rig=bpy.data.objects[b1.RIG];armor=bpy.data.objects['Byzantine_Quilted_Cuirass']
 sources={n:sampler(bpy.data.objects[n],rig) for n in ['Byzantine_Quilted_Cuirass','Male_Peasant_Body']}
 buckle=round_buckle(bpy.data.objects[BUCKLE]);covers=[cover(side,rig,sources,armor) for side in ['L','R']]
 assert beard_variant.protected_digest(protected)==digest
 assert not any(o.name.startswith('Hoplite_Guard_') for o in bpy.data.objects) and 'Byzantine_Mail_Gorget' not in bpy.data.objects
 candidate=HERE/'hoplite_shoulder_cover.blend';bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
 old=json.loads((base.parent/'manifest.json').read_text())
 m={'object':beard_variant.OBJECT,'variant':'black_beard','source':str(base),'source_sha256':sha(base),'candidate':str(candidate),'candidate_sha256':sha(candidate),'protected_object_sha256':digest,'buckle':buckle,'shoulders':covers,'actions':old['actions'],'builder_sha256':sha(HERE/'build.py'),'status':'Original torso retained, basic shoulder covers and rounded buckle proposed. Source motions/fingers retained. Appearance and fit review pending; no atlas/install.'}
 (HERE/'manifest.json').write_bytes(json.dumps(m,indent=2).encode());print('## Shoulder covers saved',[(r['vertices'],r['faces']) for r in covers],'buckle frame vertices adjusted',len(buckle['changed_frame_vertex_ids']),flush=True)
if __name__=='__main__':main()
