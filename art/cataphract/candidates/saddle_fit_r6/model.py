"""Fixed anatomical saddle opening and curved native 3D tack; no pose edits."""
import bpy,bmesh,math,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

FRONT='Cataphract_R6_Front_Quarter_Armor'
HIND='Cataphract_R6_Hind_Quarter_Armor'
TACK='Cataphract_R6_Original_Straps_Stirrups'
BLANKET='Cataphract_R6_Team_Saddle_Blanket'
Y0=-.28;SEAT_BOTTOM=1.369407;SEAT_TOP=1.424407
RED=(.31855,.010023,.010023);BLUE=(.010023,.060,.31855)

def smooth(t):
 t=max(0.,min(1.,t));return t*t*(3-2*t)

def limit(z,front):
 # Narrow opening beneath the rider widens only where the blanket occupies it.
 s=smooth((z-1.03)/.29)
 return -.385-.17*s if front else -.175+.20*s

def sections(original):
 out=[];report=[]
 for front,name in ((True,FRONT),(False,HIND)):
  ob=original.copy();ob.data=original.data.copy();ob.name=name;bpy.context.scene.collection.objects.link(ob)
  ob.hide_render=False;ob.hide_viewport=False
  group=ob.vertex_groups.new(name='R6_Anatomical_'+('Front' if front else 'Hind'))
  selected=0
  for v in ob.data.vertices:
   d=limit(v.co.z,front)-v.co.y
   w=max(0.,min(1.,.5+(d if front else -d)/.14))
   if w>0:group.add([v.index],w,'REPLACE')
   if w>.5:selected+=1
  assert selected>300,(name,selected)
  mask=ob.modifiers.new('R6_Curved_Saddle_Opening','MASK');mask.vertex_group=group.name
  mask.threshold=.5;mask.use_smooth=True;ob.modifiers.move(len(ob.modifiers)-1,0)
  ob['equipment_region']='front chest/shoulder/foreleg curtain' if front else 'hindquarters to rear saddle'
  ob['opening_design']='Fixed rest-space curved mask, independent of animation and collision'
  report.append({'name':name,'vertices_inside':selected,'lower_boundary_Y_m':limit(.8,front),
   'upper_boundary_Y_m':limit(1.4,front),'group':group.name,'smooth_mask_threshold':.5})
  out.append(ob)
 return out,report

def components(mesh):
 adj=[set() for v in mesh.vertices]
 for e in mesh.edges:a,b=e.vertices;adj[a].add(b);adj[b].add(a)
 seen=set();out=[]
 for i in range(len(adj)):
  if i in seen:continue
  seen.add(i);stack=[i];ids=[]
  while stack:
   v=stack.pop();ids.append(v)
   for k in adj[v]-seen:seen.add(k);stack.append(k)
  out.append(ids)
 return out

def mesh(name,verts,faces,mat,parent,uvs=None):
 me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(verts,[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
 ob.parent=parent;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
 me.materials.append(mat)
 for p in me.polygons:p.use_smooth=True
 if uvs:
  uv=me.uv_layers.new(name='Saddle_Physical_Meters')
  for p in me.polygons:
   for li in p.loop_indices:uv.data[li].uv=uvs[me.loops[li].vertex_index]
 return ob

def leather(source):
 mat=source.copy();mat.name='Cataphract_R6_Saddle_Leather';mat.use_nodes=True;mat['team_colour']=False
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 bs.inputs['Roughness'].default_value=.72;bs.inputs['Metallic'].default_value=0
 bs.inputs['Base Color'].default_value=(.075,.032,.013,1)
 tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=150
 nt.links.new(tc.outputs['Generated'],noise.inputs['Vector'])
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.0007;bump.inputs['Strength'].default_value=.20
 nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
 return mat

def cloth(source):
 mat=source.copy();mat.name='Cataphract_R6_Team_Blanket_Cloth';mat.use_nodes=True;mat['team_colour']=True
 mat['equipment_region']='saddle_blanket_only';mat['team_colour_tint_node']='R6_Team_Tint'
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 tint=nt.nodes.new('ShaderNodeRGB');tint.name='R6_Team_Tint';tint.outputs[0].default_value=(*RED,1)
 uv=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=250
 nt.links.new(uv.outputs['UV'],noise.inputs['Vector'])
 shade=nt.nodes.new('ShaderNodeMapRange');shade.inputs['To Min'].default_value=.74;shade.inputs['To Max'].default_value=.98
 nt.links.new(noise.outputs['Fac'],shade.inputs['Value'])
 color=nt.nodes.new('ShaderNodeMixRGB');color.blend_type='MULTIPLY';color.inputs[0].default_value=1
 nt.links.new(tint.outputs[0],color.inputs[1]);nt.links.new(shade.outputs[0],color.inputs[2]);nt.links.new(color.outputs[0],bs.inputs['Base Color'])
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.0004;bump.inputs['Strength'].default_value=.18
 nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
 bs.inputs['Metallic'].default_value=0;bs.inputs['Roughness'].default_value=.86;bs.inputs['Sheen Weight'].default_value=.15
 mat.diffuse_color=(*RED,1)
 return mat

def tack(original,armor,gk):
 ob=original.copy();ob.data=original.data.copy();ob.name=TACK;bpy.context.scene.collection.objects.link(ob)
 bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table();remove=[];protected=[];roles={}
 for ids in components(ob.data):
  pts=np.array([list(ob.data.vertices[i].co) for i in ids]);dim=np.ptp(pts,axis=0)
  faces=[p for p in ob.data.polygons if set(p.vertices).issubset(ids)];mis={p.material_index for p in faces}
  replacement=mis=={1} or (mis=={0} and len(ids)==8 and dim[2]<.31 and dim[1]>.06)
  if replacement:remove.extend(bm.verts[i] for i in ids)
  else:protected.extend(tuple(ob.data.vertices[i].co) for i in ids)
  role='blanket' if mis=={1} else ('seat_bows_flaps' if replacement else 'straps_stirrups')
  roles[role]=roles.get(role,0)+1
 assert roles=={'blanket':8,'seat_bows_flaps':5,'straps_stirrups':4},roles
 bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(ob.data);bm.free();ob.data.update()
 assert sorted(tuple(v.co) for v in ob.data.vertices)==sorted(protected)
 leather_mat=leather(original.data.materials[0]);cloth_mat=cloth(original.data.materials[1]);made=[]
 # Fit blanket to the real posed horse and the new visible shell, never by hiding skin.
 pts=[];tris=[];offset=0
 for source in [bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'],*armor]:
  co,tr=gk.world_mesh(source);pts.extend(co.tolist());tris.extend((tr+offset).tolist());offset+=len(co)
 tree=BVHTree.FromPolygons(pts,tris,all_triangles=True)
 N,M=48,24;maxangle=math.radians(72);verts=[];uvs=[];faces=[];push=[]
 for i in range(N+1):
  a=-maxangle+2*maxangle*i/N
  for j in range(M+1):
   t=j/M;half=.31-.035*(abs(a)/maxangle)**8
   p=Vector((.302*math.sin(a),Y0+half*(2*t-1),1.059+.302*math.cos(a)))
   n=Vector((math.sin(a),0,math.cos(a)));start=p+n*1.4;hit=tree.ray_cast(start,-n,3.)
   if hit[0] is not None:
    wanted=hit[0]+n*.026
    if wanted.dot(n)>p.dot(n):push.append((wanted-p).length);p=wanted
   verts.append(list(ob.matrix_world.inverted()@p));uvs.append(((a+maxangle)*.302,t*.62))
 for i in range(N):
  for j in range(M):
   k=i*(M+1)+j;faces.append((k,k+M+1,k+M+2,k+1))
 # Resolve edge bridging over the curved armor boundary on this static cloth
 # surface. This is a bounded fit, not a cloth simulation or frame-dependent mask.
 armor_trees=[gk.world_bvh(a) for a in armor];cloth_points=np.array([list(ob.matrix_world@Vector(p)) for p in verts])
 start_points=cloth_points.copy();control_triangles=np.array([(a,b,c) for a,b,c,d in faces]+[(a,c,d) for a,b,c,d in faces])
 edge_counts=[]
 for iteration in range(12):
  cloth_tree=BVHTree.FromPolygons(cloth_points.tolist(),control_triangles.tolist(),all_triangles=True)
  changes={};hits=0
  for armor_tree in armor_trees:
   ids=sorted({a for a,b in cloth_tree.overlap(armor_tree)});hits+=len(ids)
   for tri_id in ids:
    ids_v=control_triangles[tri_id];centre=Vector(cloth_points[ids_v].mean(0));hit=armor_tree.find_nearest(centre)
    if hit[0] is None:continue
    point,normal,_,distance=hit
    # Source shell normals are outward; confirm a radial outward component.
    radial=Vector((centre.x,0,centre.z-1.059))
    if normal.dot(radial)<0:normal=-normal
    delta=point+normal*.018-centre
    if delta.dot(normal)<0:delta=normal*.006
    if delta.length>.035:delta=delta.normalized()*.035
    for idx in ids_v:changes.setdefault(int(idx),[]).append(np.array(delta))
  edge_counts.append(hits)
  if hits==0:break
  for idx,values in changes.items():
   trial=cloth_points[idx]+np.mean(values,axis=0)
   d=trial-start_points[idx]
   if np.linalg.norm(d)>.05:trial=start_points[idx]+d/np.linalg.norm(d)*.05
   cloth_points[idx]=trial
 verts=[list(ob.matrix_world.inverted()@Vector(p)) for p in cloth_points]
 blanket=mesh(BLANKET,verts,faces,cloth_mat,ob,uvs)
 blanket['team_colour']=1.0;blanket['team_colour_region']='saddle_blanket_only'
 thick=blanket.modifiers.new('Blanket_Padded_Thickness','SOLIDIFY');thick.thickness=.008;thick.offset=0
 # Thickness and normals can invalidate a control-surface-only fit. Audit and
 # correct the actual native modifier result as a separate bounded stage.
 solid_counts=[]
 for iteration in range(10):
  blanket.data.update();bpy.context.view_layer.update();co,tr=gk.world_mesh(blanket)
  assert len(co)==2*len(verts),'Unexpected Solidify vertex correspondence'
  cloth_tree=BVHTree.FromPolygons(co.tolist(),tr.tolist(),all_triangles=True);changes={};hits=0
  for armor_tree in armor_trees:
   ids=sorted({a for a,b in cloth_tree.overlap(armor_tree)});hits+=len(ids)
   for idx in ids:
    centre=Vector(co[tr[idx]].mean(0));point,normal,_,distance=armor_tree.find_nearest(centre)
    radial=Vector((centre.x,0,centre.z-1.059))
    if normal.dot(radial)<0:normal=-normal
    delta=point+normal*.014-centre
    if delta.dot(normal)<0:delta=normal*.004
    if delta.length>.02:delta=delta.normalized()*.02
    for vi in tr[idx]%len(verts):changes.setdefault(int(vi),[]).append(np.array(delta))
  solid_counts.append(hits)
  if hits==0:break
  for idx,values in changes.items():
   trial=cloth_points[idx]+np.mean(values,axis=0);d=trial-start_points[idx]
   if np.linalg.norm(d)>.05:trial=start_points[idx]+d/np.linalg.norm(d)*.05
   cloth_points[idx]=trial;blanket.data.vertices[idx].co=ob.matrix_world.inverted()@Vector(trial)
 blanket.data.update();bpy.context.view_layer.update()
 made.append(blanket)
 # Seat maintains the original central rider support height, but rounds its plan and shallow dish.
 vs=[];fs=[];layers=[];segments=64
 for bottom in (True,False):
  centre=len(vs);vs.append((0,Y0,SEAT_BOTTOM if bottom else SEAT_TOP));rings=[]
  for step in range(1,9):
   ring=[];r=step/8
   for k in range(segments):
    a=2*math.pi*k/segments;c,s=math.cos(a),math.sin(a)
    x=.15*math.copysign(abs(c)**.8,c)*r;y=.23*math.copysign(abs(s)**.8,s)*r
    z=SEAT_BOTTOM if bottom else SEAT_TOP+.009*(x/.15)**2+.021*(y/.23)**4
    ring.append(len(vs));vs.append((x,Y0+y,z))
   rings.append(ring)
  for k in range(segments):fs.append((centre,rings[0][k],rings[0][(k+1)%segments]))
  for a,b in zip(rings,rings[1:]):
   for k in range(segments):fs.append((a[k],b[k],b[(k+1)%segments],a[(k+1)%segments]))
  layers.append(rings[-1])
 for k in range(segments):fs.append((layers[0][k],layers[0][(k+1)%segments],layers[1][(k+1)%segments],layers[1][k]))
 seat=mesh('Cataphract_R6_Curved_Saddle_Seat',vs,fs,leather_mat,ob);made.append(seat)
 # Filled arched pommel/cantle; soft edges on these new isolated parts only.
 for sign,width,height,label in ((-1,.12,.090,'Pommel'),(1,.15,.11,'Cantle')):
  vs=[];fs=[];NX,NZ=40,8
  for side in (-1,1):
   for i in range(NX+1):
    x=width*(2*i/NX-1);arc=math.sqrt(max(0,1-(x/width)**2))
    for j in range(NZ+1):
     z=SEAT_TOP+.003+.015*(x/width)**2+(.025+(height-.025)*arc)*j/NZ
     y=Y0+sign*(.224+.020*(x/width)**2)+side*.019
     vs.append((x,y,z))
  layer=(NX+1)*(NZ+1)
  for side in (0,1):
   for i in range(NX):
    for j in range(NZ):
     k=side*layer+i*(NZ+1)+j;fs.append((k,k+NZ+1,k+NZ+2,k+1))
  for i in range(NX):
   for j in (0,NZ):
    k=i*(NZ+1)+j;fs.append((k,k+NZ+1,k+NZ+1+layer,k+layer))
  for i in (0,NX):
   for j in range(NZ):
    k=i*(NZ+1)+j;fs.append((k,k+1,k+1+layer,k+layer))
  bow=mesh('Cataphract_R6_Curved_'+label,vs,fs,leather_mat,ob);made.append(bow)
  bevel=bow.modifiers.new('Rounded_Leather_Edges','BEVEL');bevel.width=.004;bevel.segments=3
 # Rounded leather flaps replace side boxes, preserving original strap anchors.
 outline=[(-.15,-.025),(.15,-.025),(.17,-.05),(.17,-.12)]
 outline +=[(.17*math.cos(a),-.12-.145*math.sin(a)) for a in np.linspace(0,math.pi,33)[1:]]
 outline +=[(-.17,-.05)]
 for side in (-1,1):
  vs=[];fs=[];L=len(outline)
  for depth in (-.007,.007):
   vs +=[(side*(.235+.085*math.sqrt(max(0,(-.025-z)/.24)))+depth,Y0-.04+y,1.354407+z) for y,z in outline]
  fs.extend([tuple(reversed(range(L))),tuple(range(L,2*L))])
  for k in range(L):kk=(k+1)%L;fs.append((k,kk,kk+L,k+L))
  flap=mesh('Cataphract_R6_Curved_Leather_Flap_'+('L' if side>0 else 'R'),vs,fs,leather_mat,ob);made.append(flap)
 return ob,made,{'identified_original_components':roles,'protected_strap_stirrup_vertices':len(protected),
  'new_objects':[o.name for o in made],'cloth_fit_ray_samples':(N+1)*(M+1),'cloth_outward_push_vertices':len(push),
  'cloth_max_push_m':max(push,default=0),'central_seat_top_m':SEAT_TOP,'team_colour_region':BLANKET,
  'curved_edge_fit_crossed_control_faces_per_iteration':edge_counts,
  'solidified_edge_fit_crossed_faces_per_iteration':solid_counts,
  'curved_edge_fit_max_displacement_m':float(np.linalg.norm(cloth_points-start_points,axis=1).max()),
  'leather_team_colour':False,'blanket_shader':'Native team RGB times procedural cloth variation; native bump and sheen; no sprite painting'}
