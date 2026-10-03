"""Fitted head/poll and throat coverage on preserved human-authored horse anatomy."""
import bpy,bmesh,math,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(R/'art/cataphract/candidates/barding_r3'))
from fitted_armor import components
HEAD='Cataphract_R8_Poll_Cheek_Face_Armor'
NECK='Cataphract_R8_Fitted_Throat_Neck_Armor'
OLD_HEAD='Cataphract_R3_Fitted_Brow_Nose_Cheek_Armor'
OLD_NECK='Cataphract_R3_Full_Neck_Scale_Hood'
CLEAR=.022
HEAD_CLEAR=.018
def head_angle(y):
 t=max(0.,min(1.,(y-.012)/.045));t=t*t*(3-2*t)
 return .14+2.53*t

class Fitter:
 def __init__(self):
  self.horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
  self.rig=next(m.object for m in self.horse.modifiers if m.type=='ARMATURE')
  self.head=self.rig.data.bones['Head'].matrix_local
  self.inv=self.head.inverted();self.axis=self.head.to_3x3()
  self.coords=[v.co.copy() for v in self.horse.data.vertices]
  self.groups={g.index:g.name for g in self.horse.vertex_groups}
  parts=components(self.horse.data)
  self.head_ids=set(next(p for p in parts if len(p)==1624))
  self.neck_ids=set(next(p for p in parts if len(p)==413))
  self.torso_ids={i for p in parts if len(p) in (987,365) for i in p}
  self.horse.data.calc_loop_triangles()
  self.triangles={};self.misses=[]
  for name,ids in [('head',self.head_ids),('neck',self.neck_ids|self.head_ids|self.torso_ids)]:
   faces=[tuple(t.vertices) for t in self.horse.data.loop_triangles if set(t.vertices).issubset(ids)]
   if name=='head':
    # Ear tips are not part of a face guard's fitting surface.
    faces=[f for f in faces if not ((q:=self.inv@(sum((self.coords[i] for i in f),Vector())/3)).z>.14 and q.y<.055 and abs(q.x)>.025)]
   assert len(faces)>300,(name,len(faces))
   self.triangles[name]=faces
  self.trees={n:BVHTree.FromPolygons(self.coords,f,all_triangles=True) for n,f in self.triangles.items()}
 def fit(self,centre,direction,kind):
  n=direction.normalized();hit=self.trees[kind].ray_cast(centre+n*1.5,-n)
  assert hit[0] is not None,('Missed required anatomical ray',kind,list(centre),list(n))
  pos=hit[0];ids=self.triangles[kind][hit[2]]
  a,b,c=(self.coords[i] for i in ids);v0=b-a;v1=c-a;v2=pos-a
  d00=v0.dot(v0);d01=v0.dot(v1);d11=v1.dot(v1);den=d00*d11-d01*d01
  assert abs(den)>1e-16
  u=(d11*v2.dot(v0)-d01*v2.dot(v1))/den;v=(d00*v2.dot(v1)-d01*v2.dot(v0))/den
  coeff=np.maximum((1-u-v,u,v),0);coeff/=coeff.sum();weights={}
  for idx,f in zip(ids,coeff):
   for g in self.horse.data.vertices[idx].groups:
    key=self.groups[g.group];weights[key]=weights.get(key,0)+float(f)*g.weight
  return pos+n*(HEAD_CLEAR if kind=='head' else CLEAR),weights
 def mesh(self,name,verts,faces,weights,uv,donor):
  assert len(faces)>600,(name,len(faces))
  me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata([list(p) for p in verts],[],faces);me.update()
  ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
  ob.parent=self.rig;ob.matrix_parent_inverse=Matrix.Identity(4)
  for i,ws in enumerate(weights):
   total=sum(ws.values());assert total>.99
   for bone,w in ws.items():
    vg=ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone);vg.add([i],w/total,'REPLACE')
  for p in me.polygons:p.use_smooth=True
  # Keep the existing calibrated shader; adjust only the new mesh's UV lengths.
  # A normalized U would cram a whole face-width of plates into the narrow poll.
  mappings=json.loads((R/'art/cataphract/review/varangian_barding_r4/manifest.json').read_text())['mappings']
  mapping=mappings[donor];pts=np.array([list(p) for p in verts]).reshape(-1,73,3)
  across=np.c_[np.zeros(len(pts)),np.cumsum(np.linalg.norm(np.diff(pts,axis=1),axis=2),axis=1)]
  across-=across[:,36,None]
  vertical=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts[:,36],axis=0),axis=1))]
  metric_uv=np.stack((across/mapping['meters_per_U'],np.repeat((vertical/mapping['meters_per_V'])[:,None],73,axis=1)),axis=2).reshape(-1,2)
  layer=me.uv_layers.new(name='Fitted_armor_lamellae')
  for p in me.polygons:
   for li in p.loop_indices:layer.data[li].uv=metric_uv[me.loops[li].vertex_index]
  arm=ob.modifiers.new('Follow_original_horse_weights','ARMATURE');arm.object=self.rig
  arm.use_deform_preserve_volume=next(m for m in self.horse.modifiers if m.type=='ARMATURE').use_deform_preserve_volume
  dense=ob.modifiers.new('Dense_skin_fit','SUBSURF');dense.subdivision_type='SIMPLE';dense.levels=1;dense.render_levels=1
  if name==NECK:
   wrap=ob.modifiers.new('Fit_actual_horse_surface','SHRINKWRAP');wrap.target=bpy.data.objects['Kenchoo_Barding_Collider']
   wrap.wrap_method='NEAREST_SURFACEPOINT';wrap.wrap_mode='ABOVE_SURFACE';wrap.offset=CLEAR
  thick=ob.modifiers.new('Steel_shell_thickness','SOLIDIFY');thick.thickness=.005;thick.offset=0
  ob.data.materials.append(bpy.data.objects[donor].material_slots[0].material)
  ob['equipment_region']='horse poll, face and cheeks' if name==HEAD else 'horse neck and throat'
  ob['fitting_note']='Real horse surface; original triangle-interpolated skin weights; explicit eye/poll landmarks'
  return ob
 def build_head(self):
  rows,cols=49,73;verts=[];weights=[];uv=[];params=[]
  for r,y in enumerate(np.linspace(-.055,.326,rows)):
   # Narrow between the ear roots, then smoothly widen over forehead and cheeks.
   angle_max=head_angle(y)
   centre=self.head@Vector((0,float(y),0))
   for c,a in enumerate(np.linspace(-angle_max,angle_max,cols)):
    n=self.axis@Vector((math.sin(a),0,math.cos(a)))
    p,w=self.fit(centre,n,'head');verts.append(p);weights.append(w)
    uv.append((c/(cols-1),r/(rows-1)));params.append((float(y),float(a)))
  faces=[];cut=[]
  for r in range(rows-1):
   for c in range(cols-1):
    ids=(r*cols+c,r*cols+c+1,(r+1)*cols+c+1,(r+1)*cols+c)
    # Each corner must clear the dedicated eye aperture, not just its face centre.
    eyes=[((params[i][0]-.1165)/.035)**2+((abs(params[i][1])-1.447)/.42)**2 for i in ids]
    if min(eyes)<1.0:cut.extend(ids);continue
    faces.append(ids)
  ob=self.mesh(HEAD,verts,faces,weights,uv,OLD_HEAD)
  for name,ids in [('Poll_between_ears',[i for i,(y,a) in enumerate(params) if y<.035 and abs(a)<.46]),
                   ('Cheek_protection',[i for i,(y,a) in enumerate(params) if .04<y<.28 and abs(a)>1.7]),
                   ('Eye_aperture_edges',list(set(cut)))]:
   assert len(ids)>30,(name,len(ids));g=ob.vertex_groups.new(name=name);g.add(ids,1.,'REPLACE')
  return ob
 def build_neck(self):
  # Keep the original R3 backing, bone groups, UVs and evaluated fitting stack.
  # Its grid contains the unused throat points: restore the requested faces on
  # a copy, rather than reconstructing and moving the entire rear neck surface.
  source=bpy.data.objects[OLD_NECK];ob=source.copy();ob.data=source.data.copy();ob.name=NECK
  bpy.context.scene.collection.objects.link(ob);ob.hide_render=False;ob.hide_viewport=False
  rows,cols=27,49;assert len(ob.data.vertices)==rows*cols
  verts=[v.co.copy() for v in ob.data.vertices];raw=[self.inv@p for p in verts]
  def allowed(ids):
   if any(raw[i].y>.18 and verts[i].z>1.30 for i in ids):return False
   return not any(-.060<raw[i].y<.326 and abs(math.atan2(raw[i].x,raw[i].z))<head_angle(raw[i].y+.012)+.03 for i in ids)
  bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table();bm.verts.index_update()
  for face in list(bm.faces):
   if not allowed(tuple(v.index for v in face.verts)):bm.faces.remove(face)
  existing={frozenset(v.index for v in f.verts) for f in bm.faces};uv=bm.loops.layers.uv['Fitted_armor_lamellae']
  added=0;front=[]
  for r in range(rows-1):
   for col in range(cols-1):
    ids=(r*cols+col,(r+1)*cols+col,(r+1)*cols+col+1,r*cols+col+1)
    if not allowed(ids):continue
    if frozenset(ids) not in existing:
     face=bm.faces.new([bm.verts[i] for i in ids]);face.smooth=True;added+=1
     for loop in face.loops:
      i=loop.vert.index;loop[uv].uv=(i%cols/(cols-1),i//cols/(rows-1))
    if any(raw[i].y>.07 for i in ids):front.extend(ids)
  bm.to_mesh(ob.data);bm.free();ob.data.update()
  assert np.array_equal([list(v.co) for v in ob.data.vertices],[list(v.co) for v in source.data.vertices])
  ids=list(set(front));assert len(ids)>20 and added>10,(len(ids),added)
  g=ob.vertex_groups.new(name='Added_front_throat_coverage');g.add(ids,1.,'REPLACE')
  ob['restored_throat_faces']=added
  ob['equipment_region']='horse neck and restored front throat; original backing coordinates retained'
  return ob
