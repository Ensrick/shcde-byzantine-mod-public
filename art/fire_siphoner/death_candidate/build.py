"""Assemble a baked death and its ground effects on a fresh immutable source."""
import bpy,sys,json,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;ART=HERE.parent.parent;OUT=HERE/'r1'
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions')]
import b1_common as b1,anim_cookbook as ac,gear_kit as gk
kind=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'arrow';assert kind in ('arrow','forward')
data=json.loads((OUT/f'{kind}_bake.json').read_text(encoding='utf-8'));source=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(source)==data['source_sha256']
rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];scene=bpy.context.scene;ctx=b1.Ctx();poses=[{k:(Quaternion(q),Vector(l)) for k,(q,l) in p.items()} for p in data['poses']];times=list(range(1,len(poses)+1));release=data['release'];end=data['settled_frame'];last=times[-1]
a=b1.write_action(ctx,'FS_Death_'+kind.title()+'_R1',times,poses);keys={}
for n,q in ctx.finger_pose.items():
 for i in range(4):keys[(f'pose.bones["{n}"].rotation_quaternion',i)]=[v for f in times for v in (f,q[i])]
ac.replace_keys(a,keys);a.use_fake_user=True;ac.play(rig,a);scene.frame_set(1)
def put(keys,field,values,t):
 for i,v in enumerate(values):keys.setdefault((field,i),[]).extend([t,float(v)])
def transforms(obj,name,mats):
 keys={};prev=None
 for f,m in zip(times,mats):
  l,q,s=m.decompose()
  if prev is not None:q.make_compatible(prev)
  prev=q.copy()
  for field,v in [('location',l),('rotation_quaternion',q),('scale',s)]:put(keys,field,v,f)
 action=ac.write_keys(name,obj,keys);action.use_fake_user=True;ac.play(obj,action);return action
ac.play(prop,bpy.data.actions['FS_Alert_Idle_R1_Prop']);scene.frame_set(1);mount=prop.matrix_basis.copy();prop.animation_data_clear()
held_action=transforms(prop,a.name+'_Held_Siphon',[mount]*len(times))
def visibility(obj,events):
 for f,visible in events:
  obj.hide_render=not visible;obj.hide_viewport=not visible;obj.keyframe_insert('hide_render',frame=f);obj.keyframe_insert('hide_viewport',frame=f)
 for fc in ac.channelbag(obj.animation_data.action).fcurves:
  if fc.data_path in ('hide_render','hide_viewport'):
   for k in fc.keyframe_points:k.interpolation='CONSTANT'
visibility(prop,[(1,True),(release-1,True),(release,False),(last,False)])
drop=prop.copy();drop.data=prop.data.copy();drop.animation_data_clear();drop.name='FS_Death_'+kind+'_Dropped_Siphon';drop.parent=None;drop.parent_type='OBJECT';drop.parent_bone='';drop.matrix_parent_inverse=Matrix.Identity(4);scene.collection.objects.link(drop)
# Art-directed clearance on the simulated drop: the coarse proxies do not solve
# body/prop collision. Ease the released weapon to the open side, without changing
# the Bullet rotation, vertical fall, source grip or model. Recheck real geometry.
drop_mats=[]
for f,m in zip(times,data['siphon_world']):
 m=Matrix(m);u=max(0,min(1,(f-release+1)/6));u=u*u*(3-2*u)
 if f>=release:m.translation.x-=.65*u
 drop_mats.append(m)
drop_action=transforms(drop,a.name+'_Dropped_Siphon',drop_mats);visibility(drop,[(1,False),(release-1,False),(release,True),(last,True)])
arrow=None;arrow_info=None
def material(name,colour,roughness,metallic=0.):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=colour;p.inputs['Roughness'].default_value=roughness;p.inputs['Metallic'].default_value=metallic;m.diffuse_color=colour;return m
if kind=='arrow':
 scene.frame_set(1);spec=json.loads((OUT/'knight_arrow.json').read_text(encoding='utf-8'));mesh=bpy.data.meshes.new('FS accepted knight death arrow');mesh.from_pydata(spec['vertices'],[],spec['faces']);mesh.update();arrow=bpy.data.objects.new('FS_Death_Arrow_R1',mesh);scene.collection.objects.link(arrow)
 for m in spec['materials']:mesh.materials.append(material('FS Death '+m['name'],m['base_color'],m['roughness'],m['metallic']))
 for f,mi in zip(mesh.polygons,spec['material_indices']):f.material_index=mi
 chest=rig.pose.bones['spine_03'];centre=rig.matrix_world@chest.head;origin=Vector((centre.x-.035,centre.y-1,centre.z+.065))
 co,tris=ac.world_mesh(bpy.data.objects['FS_Fantasy_Scaled_Torso_Skirt']);tree=BVHTree.FromPolygons(co.tolist(),tris.tolist(),all_triangles=True);hit,normal,idx,distance=tree.ray_cast(origin,Vector((0,1,0)));assert hit is not None,'No evaluated armor chest entry'
 out=Vector((-.12,-1,.08)).normalized();entry=spec['entry_local_z_target'];world=Matrix.Translation(hit-out*entry)@Vector((0,0,1)).rotation_difference(out).to_matrix().to_4x4();arrow.parent=rig;arrow.parent_type='BONE';arrow.parent_bone='spine_03';bpy.context.view_layer.update();arrow.matrix_world=world;bpy.context.view_layer.update();arrow_info={'object':arrow.name,'source':spec['source'],'source_sha256':spec['source_sha256'],'entry_world':list(hit),'entry_local_z':entry,'chest_mount':[list(row) for row in (rig.matrix_world@chest.matrix).inverted()@arrow.matrix_world],'relative_size_scale':.4,'vertices':len(mesh.vertices),'world_axis':list(out)}
 visibility(arrow,[(1,True),(last,True)])
scene.frame_set(end);centre=rig.matrix_world@rig.pose.bones['spine_02'].head
rng=np.random.default_rng(7);n=28;theta=np.linspace(0,2*np.pi,n,endpoint=False);radii=(.39+.09*(.5+.5*np.sin(theta*3+.7)))*(.85+.3*rng.random(n));radii=np.convolve(np.r_[radii[-2:],radii,radii[:2]],np.ones(5)/5,mode='valid')
verts=[(centre.x+float(radii[j])*math.cos(2*math.pi*j/n),centre.y+float(radii[j])*.8*math.sin(2*math.pi*j/n),b1.GROUND_Z+.0015) for j in range(n)]
mesh=bpy.data.meshes.new('FS death final pool');mesh.from_pydata(verts,[],[tuple(range(n))]);mesh.update();blood=bpy.data.objects.new('FS_Death_'+kind+'_Blood',mesh);scene.collection.objects.link(blood);mesh.materials.append(material('FS Death Blood '+kind,(.30,.015,.015,1),.75));blood.visible_shadow=False;visibility(blood,[(1,False),(end-1,False),(end,True),(last,True)])
scene.frame_start=1;scene.frame_end=last;scene.render.fps=30;scene.frame_set(1);candidate=OUT/f'fire_siphoner_{kind}_death_r1.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
record={'source':str(source),'source_sha256':sha(source),'candidate':str(candidate),'candidate_sha256':sha(candidate),'actions':{'body':a.name,'held':held_action.name,'drop':drop_action.name},'objects':{'held':prop.name,'drop':drop.name,'blood':blood.name,'arrow':arrow.name if arrow else None},'kind':kind,'range':[1,last],'fps_preview':30,'release':release,'settled_frame':end,'corpse_hold_frames':[end,last],'blood':{'visible_from':end,'plane_world_z':b1.GROUND_Z+.0015,'centre':list(centre.xy),'radius_range':list(map(float,(radii.min(),radii.max()))),'geometry':'28-point seeded ground contour, Hoplite blood pigment; world-space placement'},'arrow':arrow_info,'physics':data['physics'],'builder_sha256':sha(__file__),'simulation_sha256':sha(HERE/'simulate.py'),'bake_sha256':sha(OUT/f'{kind}_bake.json'),'status':'Candidate requires fresh audit and author multi-angle review; no export/install.'}
record['drop_clearance_layer']={'method':'Six-frame smoothstep offset to the open left side after release. Bullet orientation and vertical motion retained. Not a physical body/weapon collision solution.','world_x_offset_m':-.65,'frames':[release,release+5]}
(OUT/f'{kind}_receipt.json').write_text(json.dumps(record,indent=2),encoding='utf-8');print('DEATH ASSEMBLED',kind,flush=True)
