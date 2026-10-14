"""Fit native left cuff to the original wrist; positive bone-mounted round supports."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(H.parent/'wrist_connection_r111'));from wrist_metrics import surface
# Pure numerical helpers from the source-matched approved wrist fitter. No builder imports.
sys.path.insert(0,str(R.parent/'shcde-mameluke-design/art/mameluke/design_r101'))
from glove_profile import section,hull
case=n.read(H/'case.json');diag=n.read(H/'anatomy_probe.json');source=R/case['actor']['scene'];assert n.sha(source)==case['actor']['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();n.retain();before=n.protected()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];w=np.array(diag['wrist']);basis=np.array(diag['basis']);axis=basis[:,0]
hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];hand_raw=np.array([v.co[:] for v in hand.data.vertices])
mask=next(m for m in hand.modifiers if m.type=='MASK');assert not mask.invert_vertex_group;group=hand.vertex_groups[mask.vertex_group]
mask.show_viewport=False;bpy.context.view_layer.update();q,t=n.gk.world_mesh(hand);assert len(q)==len(hand.data.vertices)
p=(q-w)@basis;rad=np.linalg.norm(p[:,1:],axis=1);ids=set(np.flatnonzero((p[:,0]>-.095)&(p[:,0]<.02)&(rad<.095)))
old={int(i):next((g.weight for g in hand.data.vertices[int(i)].groups if g.group==group.index),0) for i in ids};restored=[i for i,x in old.items() if x<1]
if restored:group.add(restored,1,'REPLACE')
mask.show_viewport=True;bpy.context.view_layer.update()

def skin(o,vertex):
 mod=next(x for x in o.modifiers if x.type=='ARMATURE');assert not mod.use_deform_preserve_volume and not mod.vertex_group
 r=mod.object;names={g.index:g.name for g in o.vertex_groups};mat=[];weights=[]
 for g in vertex.groups:
  name=names[g.group]
  if name in r.data.bones and r.data.bones[name].use_deform and g.weight>0:
   mat.append(np.array(r.matrix_world@r.pose.bones[name].matrix@r.data.bones[name].matrix_local.inverted()@r.matrix_world.inverted()@o.matrix_world));weights.append(g.weight)
 assert weights;return np.average(mat,axis=0,weights=weights)

def radius(poly,center,ray):
 ts=[]
 for p0,p1 in zip(poly,np.roll(poly,-1,axis=0)):
  m=np.column_stack([ray,-(p1-p0)])
  if abs(np.linalg.det(m))<1e-12:continue
  a,b=np.linalg.solve(m,p0-center)
  if a>0 and 0<=b<=1:ts.append(a)
 assert ts;return max(ts)

patches={}
for name,station,clearance in [('R97_Cataphract_R83_Full_Original_Torso',-.010,.002),('R97_Cataphract_R83_Full_Original_boots',.006,.004)]:
 ob=bpy.data.objects[name];raw=np.array([v.co[:] for v in ob.data.vertices],np.float32)
 z=np.load(W/(name+'_left_B.npz'),allow_pickle=True);xyz=z['weld'];faces=z['weld_faces'];rawsets=z['rawsets'];values=(xyz-w)@basis
 boundaries=[x for x in diag['layers'][name]['boundaries'] if x['station'][1]>-.02];assert len(boundaries)==1
 rim=boundaries[0]['weld_ids'];profile_points=section(q,t,w,axis,station);assert len(profile_points)>15
 profile=hull(((profile_points-w)@basis)[:,1:]);center=(profile.min(0)+profile.max(0))/2;old_center=values[rim,1:].mean(0)
 adj={i:set() for i in range(len(xyz))}
 for face in faces:
  for a,b in zip(face,np.roll(face,-1)):
   if a!=b:adj[int(a)].add(int(b));adj[int(b)].add(int(a))
 targets={}
 for i in rim:
  ray=values[i,1:]-old_center;ray/=np.linalg.norm(ray)
  targets[i]=w+basis@np.r_[station,center+ray*(radius(profile,center,ray)+clearance)]-xyz[i]
 free=[i for i in range(len(xyz)) if values[i,0]>-.11 and i not in targets and adj[i]];lookup={i:k for k,i in enumerate(free)}
 matrix=np.zeros((len(free),len(free)));rhs=np.zeros((len(free),3))
 for i,k in lookup.items():
  for j in adj[i]:
   weight=1/max(np.linalg.norm(xyz[i]-xyz[j]),.001);matrix[k,k]+=weight
   if j in lookup:matrix[k,lookup[j]]-=weight
   elif j in targets:rhs[k]+=weight*targets[j]
 solved=np.linalg.solve(matrix,rhs);deltas=dict(targets);deltas.update({i:solved[k] for i,k in lookup.items()});recon=0
 for i,delta in deltas.items():
  for raw_id in rawsets[i]:
   raw_id=int(raw_id);m=skin(ob,ob.data.vertices[raw_id]);recon=max(recon,float(np.max(np.abs((m@np.append(raw[raw_id],1))[:3]-xyz[i]))))
   ob.data.vertices[raw_id].co=(np.linalg.inv(m)@np.append(xyz[i]+delta,1))[:3]
 assert recon<2e-6;ob.data.update();bpy.context.view_layer.update()
 final=np.array([v.co[:] for v in ob.data.vertices],np.float32);changed=np.flatnonzero(np.any(final!=raw,axis=1));fixed=np.setdiff1d(np.arange(len(raw)),changed);assert np.array_equal(final[fixed],raw[fixed])
 patches[name]={'changed_vertex_ids':changed.tolist(),'original':raw[changed].tolist(),'final':final[changed].tolist(),'original_rim_ids':boundaries[0]['raw_ids'],'station_m':station,'clearance_m':clearance,'LBS_reconstruction_error_m':recon,'unchanged_vertices':len(fixed)}

# Rigid round carrier, matched to native forearm. Board/rim geometry and UVs retained.
lo=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;handmatrix=rig.matrix_world@rig.pose.bones['hand_l'].matrix
board=bpy.data.objects['R97_R72_10_00'];original_board=board.matrix_world.copy();normal=np.array(original_board.to_3x3().col[2]);normal/=np.linalg.norm(normal)
center=w-axis*.075+normal*.070
desired=original_board.copy();desired.translation=Vector(center)
root=bpy.data.objects.new('R114_Round_Forearm_Mount',None);s.collection.objects.link(root);root.parent=rig;root.parent_type='BONE';root.parent_bone='lowerarm_l';root.matrix_parent_inverse=Matrix.Translation((0,-rig.data.bones['lowerarm_l'].length,0));relative=lo.inverted()@desired;root.matrix_basis=relative
for name in ['R97_R72_10_00','R97_R72_10_01']:
 o=bpy.data.objects[name];part=original_board.inverted()@o.matrix_world;o.parent=root;o.parent_type='OBJECT';o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=part
legacy=bpy.data.objects['R97_R72_10_02'];legacy.hide_render=True
bpy.context.view_layer.update()
leather=next(m for m in bpy.data.materials if 'Leather' in m.name and m.use_nodes and not m.get('team_colour'))
new=[]
def tube(name,points,thickness):
 curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='3D';curve.resolution_u=3;curve.bevel_depth=thickness;curve.bevel_resolution=3
 spline=curve.splines.new('POLY');spline.points.add(len(points)-1);inv=root.matrix_world.inverted()
 for point,co in zip(spline.points,points):point.co=(*list(inv@Vector(co)),1)
 o=bpy.data.objects.new(name,curve);s.collection.objects.link(o);o.parent=root;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4);o.data.materials.append(leather);new.append(name);return o

# Existing closed fist receives a vertical grip in the cupped channel. Two legs
# return to the actual rear board plane, rather than a floating center-point loop.
palm=np.array(handmatrix@Vector((-.022,.045,0)));up=np.array(handmatrix.to_3x3().col[2]);ends=[palm-up*.035,palm+up*.035]
plane=center-normal*.013
mounts=[p+normal*(np.dot(plane-p,normal)) for p in ends]
tube('R114_Round_Actual_Palm_Grip',[mounts[0],ends[0],ends[1],mounts[1]],.007)
# Genuine padded leather forearm band follows the outside of the fitted armor.
strap_center=w-axis*.078;sec=[]
for angle in np.linspace(0,2*np.pi,49):sec.append(strap_center+basis[:,1]*.052*np.cos(angle)+basis[:,2]*.053*np.sin(angle))
tube('R114_Round_Forearm_Support',sec,.008)
out=strap_center+normal*.054
for i,sign in enumerate([-1,1]):
 a=out+axis*(sign*.012);b=a+normal*np.dot(plane-a,normal);tube('R114_Round_Support_Board_Link_'+str(i),[a,b],.006)
assert np.array_equal(hand_raw,np.array([v.co[:] for v in hand.data.vertices]))
after=n.protected();allowed=set(patches)|{hand.name}
for key,values in before.items():
 assert all(after[key].get(name)==value for name,value in values.items() if key!='meshes' or name not in allowed),key
s.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
dest=W/'Cataphract_Left_Cuff_Round_Shield_R114A.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
receipt={'source':case['actor']['scene'],'source_sha256':case['actor']['scene_sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':n.sha(dest),'parts':patches,'restored_original_left_wrist_visibility':restored,'old_mask_weights':old,'hand_mask_group':group.name,'round_mount':{'parent_bone':'lowerarm_l','relative':n.c.matrix(relative),'original_board_world':n.c.matrix(original_board),'new_board_world':n.c.matrix(desired),'palm_world':palm.tolist(),'new_supports':new,'legacy_grip_hidden':legacy.name},'preserved_source_signatures':before,'original_fist_coordinates_joint_actions_rest_bind_materials_UVs_and_secondary_caches_retained':True,'status':'Native fitting trial; must reopen/check and inspect, no acceptance or export.'}
(H/'fit_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
print('## R114 native left cuff and positive round support trial saved',[(k,len(v['changed_vertex_ids']))for k,v in patches.items()],len(restored),flush=True)
