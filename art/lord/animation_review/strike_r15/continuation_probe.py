"""Sequential actual-skin contact fit from the accepted complete-arm branch.

Disposable full downstroke experiment. Torso/legs use the inspected source
motion prior. Fingers, source meshes and native positive elbow hinges remain.
No production promotion is made by completing the numerical loop.
"""
from pathlib import Path
p=Path(__file__).with_name('exact_skin_endpoint.py');code=p.read_text()
# Reuse the evaluated mesh/rig machinery, not the endpoint's saved arm pose.
code=code.replace("original.copy();draft.name='Lord_R15_Exact_Skin_Endpoint_ONLY'","original.copy();draft.name='Lord_R15_Continuation_Probe'")
prefix=code.split('scene.frame_set(44);bpy.context.view_layer.update();target=')[0]
exec(compile(prefix,str(p),'exec'))
from mathutils.bvhtree import BVHTree
modules={'l':lc,'r':rc};skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso']
regions={};triangles={};av,at=gk.world_mesh(skin)
for s in 'lr':
 groups={g.index for g in skin.vertex_groups if g.name in ['lowerarm_'+s,'hand_'+s,'LORD_R7_TwistSkin' if s=='l' else 'LORD_R8_R_TwistSkin']}
 regions[s]=np.array([sum(w.weight for w in v.groups if w.group in groups)>.6 for v in skin.data.vertices]);triangles[s]=at[np.all(regions[s][at],axis=1)]
 assert np.count_nonzero(regions[s])>50 and len(triangles[s])>20
prior=json.loads((ROOT.parent/'overhead_r13/raised/fit.json').read_text());initial=[]
for s in 'lr':
 c=data['frames'][0]['arms'][s];r=prior[s]['controls'];initial.extend(np.radians([*r['shoulder'],r['flex']-c['setup']['neutral_flex_deg'],r['forearm'],r['wrist'][0],r['wrist'][2]]))
initial=np.array(initial);previous=initial.copy();history=[];count=0
# Remove inherited arm animation; only this isolated copy is authored.
armnames={n for s in 'lr' for n in data['frames'][0]['arms'][s]['setup']['names'].values()}
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in armnames):ac.channelbag(draft).fcurves.remove(fc)
weapon=bpy.data.objects['Lord_Drawn_Spathion'];weapon.rotation_mode='QUATERNION';lastq=None
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def keyed(f,keys):
 if f<=keys[0][0]:return np.array(keys[0][1],float)
 for (a,A),(b,B) in zip(keys,keys[1:]):
  if f<=b:return np.array(A)+(np.array(B)-np.array(A))*smooth((f-a)/(b-a))
 return np.array(keys[-1][1],float)
source_mid=(sourcepalms['l']+sourcepalms['r'])*.5
functions=code[code.index('def evaluate('):code.index('probe=json.loads')]
# Preserve the source's actual grip angle instead of imposing a different fist.
functions=functions.replace("np.array(axis)*sign[s]","np.array(goal_width[s])")
functions=functions.replace("120*(np.array(mid)-goal_mid)","350*(np.array(mid)-goal_mid)")
functions=functions.replace("120*(np.array(axis)-goal_axis)","350*(np.array(axis)-goal_axis)")
functions=functions.replace('range(65)','range(35)')
exec(compile(functions,str(p),'exec'))
for row in data['frames']:
 f=row['frame'];scene.frame_set(f);target=row;bpy.context.view_layer.update()
 for s,module in modules.items():controls.configure(module,rig,target['arms'][s]['setup'],apply=True,attack_wrist=True)
 lo=[];hi=[]
 for s in 'lr':
  neutral=target['arms'][s]['setup']['neutral_flex_deg']
  lo.extend(np.radians([-90,-120,-120,10-neutral,-90,-40,-15]));hi.extend(np.radians([150,120,120,140-neutral,90,40,15]))
 lo=np.array(lo);hi=np.array(hi);seed=previous.copy()
 torso.hide_viewport=False;tv,tt=gk.world_mesh(torso);torso_tree=BVHTree.FromPolygons(tv.tolist(),tt.tolist(),all_triangles=True)
 bm=bmesh.new()
 for co in tv:bm.verts.new(co)
 bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.normal_update();center=Vector(tv.mean(0));planes=[]
 for face in bm.faces:
  normal=face.normal.copy();point=face.verts[0].co
  if normal.dot(center-point)>0:normal.negate()
  planes.append([*normal,-normal.dot(point)])
 bm.free();planes=np.array(planes);torso.hide_viewport=True
 progress=smooth((f-8)/36);angle=float(keyed(f,[(0,0),(8,0),(19,80),(34,165),(44,230)]));q=Quaternion((1,0,0),math.radians(angle))
 pivot=Vector(keyed(f,[(0,list(sourcepalms['l'])),(8,list(sourcepalms['l'])),(19,(.02,-.36,1.42)),(34,(.05,-.40,1.20)),(44,(.08,-.45,1.15))]))
 goal=q.to_matrix().to_4x4()@sourceW;goal.translation=pivot-goal.to_3x3()@sockets['l']
 goal_mid=np.array((goal@sockets['l']+goal@sockets['r'])*.5);goal_axis=np.array((goal@sockets['r']-goal@sockets['l']).normalized())
 goal_width={s:q@sourcewidth[s] for s in 'lr'}
 if f<=8:
  x=initial.copy()
  for n,M in entry.items():rig.pose.bones[n].matrix_basis=M
  bpy.context.view_layer.update()
  _,m=evaluate(x);cost=0
 else:x,cost=fit(previous)
 r,m=evaluate(x);delta=m['palms']['r']-m['palms']['l'];axis=delta.normalized()
 mount_rotation=(sourcepalms['r']-sourcepalms['l']).normalized().rotation_difference(axis)
 W=mount_rotation.to_matrix().to_4x4()@sourceW;W.translation=(m['palms']['l']+m['palms']['r'])*.5-W.to_3x3()@((sockets['l']+sockets['r'])*.5)
 weapon.matrix_world=W
 angles={s:math.degrees(m['axis'].angle(bindings.height_direction(m['palms'][s],rig.matrix_world.to_3x3()@rig.pose.bones['hand_'+s].matrix.to_3x3()@Vector(target['arms'][s]['palm_axes']['width_hand_local'])))) for s in 'lr'}
 contacts={s:len(BVHTree.FromPolygons(m['vertices'].tolist(),triangles[s].tolist(),all_triangles=True).overlap(torso_tree)) for s in 'lr'}
 reach={}
 for s in 'lr':
  S,E,H=[bindings.forward_height(rig.matrix_world@rig.pose.bones[n+'_'+s].head) for n in ['upperarm','lowerarm','hand']]
  desired=goal@sockets[s];actual=m['palms'][s];maximum=(E-S).length+(H-E).length+(actual-H).length
  reach[s]={'desired_distance_m':(desired-S).length,'current_chain_reach_m':maximum,'unreachable_excess_m':max(0,(desired-S).length-maximum)}
 rec={'frame':f,'cost':cost,'reach':reach,'palms':{s:list(v) for s,v in m['palms'].items()},'spacing_error_mm':abs(delta.length-spacing)*1000,'shaft_angle_deg':angles,'forearm_torso_pairs':contacts,'profiles':m['profiles'],'controls_rad':x.tolist()};history.append(rec)
 for n in armnames:
  for prop in ['location','rotation_euler','scale']:rig.pose.bones[n].keyframe_insert(prop,frame=f)
 qq=weapon.rotation_quaternion.copy()
 if lastq and qq.dot(lastq)<0:qq.negate();weapon.rotation_quaternion=qq
 lastq=qq.copy()
 for prop in ['location','rotation_quaternion','scale']:weapon.keyframe_insert(prop,frame=f)
 previous=x.copy();print('## Continuation frame',f,'contacts',contacts,'spacing_mm',rec['spacing_error_mm'],'shaft_deg',angles,'cost',cost,flush=True)
 for n,hidden in visibility.items():bpy.data.objects[n].hide_viewport=hidden
 (ROOT/'continuation_report.json').write_text(json.dumps({'body_sha256':data['body_sha256'],'scope':'downstroke probe only; recovery not authored; not game ready','author_review':'not_reviewed','samples':history},indent=2))
 for n in visibility:bpy.data.objects[n].hide_viewport=n not in ['Male_Peasant_Arms','Lord_R14_Lamellar_Torso']
 if f>8 and (rec['spacing_error_mm']>4 or max(angles.values())>12 or any(contacts.values())):
  print('## REJECTED continuation sample',f,flush=True);break
for n,hidden in visibility.items():bpy.data.objects[n].hide_viewport=hidden
for owner in [rig,weapon]:
 for fc in ac.channelbag(owner.animation_data.action).fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_end=history[-1]['frame'];scene.frame_set(scene.frame_end);bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Lord_R15_Continuation_Probe.blend'),compress=True)
print('## Continuation isolated checkpoint saved',scene.frame_end,flush=True)
