"""R75 forward lance gallop: actual source stride, guarded carry, intact fists."""
from pathlib import Path
import json,sys,ast,hashlib,math
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');I=json.loads((H/'intake.json').read_text());O=Path(I['output'])
sys.path[:0]=[str(H.parent/'design_r74'),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(H.parent/'design_r67'),str(H.parent/'design_r70'),str(R/'art/cataphract/review/shield_collision_r71')]
import idle as old,common as c,controls,guard,bulk_surface,gear_kit as gk,render_sprites as rs,grip_contacts
from contact_geometry import crossing_pairs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
matrix_error=old.matrix_error

def prepare():
 for v in I['sources'].values():assert sha(v['scene'])==v['sha256']
 bpy.ops.wm.open_mainfile(filepath=I['sources']['approved_idle']['scene']);scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];saber=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];patch=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
 base={b.name:b.matrix_basis.copy() for b in rig.pose.bones};rig0=rig.matrix_world.copy();horse0=horse.matrix_world@horse.pose.bones['Torso2'].matrix
 native_guard=json.loads(rig['cataphract_arm_guard_setup']);fingers=[n for n in base if any(t in n for t in ['thumb','index','middle','ring','pinky','finger'])];assert len(fingers)==40
 protected_meshes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'};protected_materials={m.name:c.material_hash(m) for m in bpy.data.materials}
 protected_actions={a.name:[(fc.data_path,fc.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in fc.keyframe_points]) for fc in a.fcurves] for a in bpy.data.actions}
 for material in bpy.data.materials:material.use_fake_user=True
 for a in bpy.data.actions:a.use_fake_user=True
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;lance_rel=hand.inverted()@lance.matrix_world
 hip=rig.matrix_world@rig.pose.bones['pelvis'].matrix;saber_rel=hip.inverted()@saber.matrix_world
 for ob in [rig,horse,lance,saber]:
  if ob.animation_data:ob.animation_data.action=None
 arm=json.loads((H/'carry_source_samples.json').read_text());assert arm['source_sha256']==I['sources']['native_lance_thrust_reference']['sha256']
 selected=arm['rows'][0];assert selected['frame']==1
 for n,m in selected['basis'].items():base[n]=Matrix(m)
 # Original complete CC0 horse gait, recorded in this local game-rate library.
 gait_source=R/'art/horse/Horse_Gaits.blend'
 clock=json.loads((H/'gait_clock_regression.json').read_text());assert clock['results']['Horse_Gallop']['accepted_under20um'] and not clock['results']['Horse_Gallop_Phases']['accepted_under20um']
 assert sha(gait_source)==clock['source_sha256']
 with bpy.data.libraries.load(str(gait_source),link=False) as (a,b):b.actions=['Horse_Gallop']
 gait=b.actions[0];gait.use_fake_user=True
 captures=Path('D:/CodexArt/shcde-mameluke-design/design_r56/original_assembly.npz');meta_path=captures.with_name('assembly.json');meta=json.loads(meta_path.read_text());zf=np.load(captures);cache={k:zf[k] for k in zf.files};zf.close()
 source_names=[n for n in meta if n.startswith('Cataphract_R') or n.startswith('Kenchoo_') or n.startswith('R50_Physics_') or n.startswith('R51c_Rehung_') or n=='Mameluke_R52_Surface_Anchored_Tail_Trim']
 assert len(source_names)>=20
 frozen_source=I['sources']['original_gallop_assembly']['scene']
 with bpy.data.libraries.load(frozen_source,link=False) as (a,b):b.objects=[meta[n]['frozen'] for n in source_names]
 derived={};source_material_map={}
 for name,ob in zip(source_names,b.objects):
  scene.collection.objects.link(ob);ob.name='Mameluke_R75_Gallop_'+name;ob.parent=None;ob.matrix_world=Matrix.Identity(4);ob.hide_render=False;ob.hide_viewport=False
  assert len(ob.data.vertices)==cache[name].shape[1]
  original=bpy.data.objects.get(name)
  if original and original.type=='MESH':
   assert len(original.material_slots)==len(ob.material_slots),(name,'material slot mismatch')
   for j,slot in enumerate(original.material_slots):ob.material_slots[j].link='DATA';ob.material_slots[j].material=slot.material
  source_material_map[name]=[m.material.name if m.material else None for m in ob.material_slots]
  derived[name]=ob
 # Retain untouched raw originals, replacing only displayed horse surfaces
 # with the exact already approved native full-stride sampled geometry.
 for ob in scene.objects:
  if ob in derived.values():continue
  if ob.name.startswith('Cataphract_R') or ob.name.startswith('Kenchoo_') or ob.name.startswith('R50_Physics_') or ob.name.startswith('R51c_Rehung_') or ob.name=='Mameluke_R52_Surface_Anchored_Tail_Trim':ob.hide_render=True
 patch.data=patch.data.copy();patch.shape_key_clear()
 frame_ref=Path('D:/CodexArt/shcde-mameluke-design/design_r51/investigate/mameluke_gallop.npz');torso=np.load(frame_ref)['torso2']
 # Use the actual visible source horse as the live coverage fitting surface.
 body=derived['Kenchoo_Body_CC0_Gaits_PROOF'];text=(H.parent/'design_r63/melee.py').read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='update_patch')
 env={'np':np,'Vector':Vector,'BVHTree':BVHTree,'body':body,'patch':patch,'horse':horse,'surface':bulk_surface.surface,'torso_ref':torso[0],'angles':np.linspace(-.86,.86,49),'ys':np.linspace(-.155,.34,41)}
 exec(compile(ast.get_source_segment(text,node),str(H.parent/'design_r63/melee.py'),'exec'),env)
 return locals()

def pose(x,f):
 p=float(f)%32;s=x['scene'];rig=x['rig'];horse=x['horse'];horse.animation_data.action=x['gait'];s.frame_set(int(p),subframe=p%1);bpy.context.view_layer.update()
 hp={b.name:b.matrix_basis.copy() for b in horse.pose.bones};horse.animation_data.action=None
 for b in horse.pose.bones:b.matrix_basis=hp[b.name]
 for n,m in x['base'].items():rig.pose.bones[n].matrix_basis=m
 # Transport the complete mounted pose from the original saddle reference.
 seat=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@x['horse0'].inverted();rig.matrix_world=seat@x['rig0'];bpy.context.view_layer.update()
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;hip=rig.matrix_world@rig.pose.bones['pelvis'].matrix
 x['lance'].matrix_world=hand@x['lance_rel'];x['saber'].matrix_world=hip@x['saber_rel'];bpy.context.view_layer.update()
 i=int(p);u=p-i
 for n,ob in x['derived'].items():
  q=x['cache'][n][i]*(1-u)+x['cache'][n][i+1]*u;ob.data.vertices.foreach_set('co',q.ravel());ob.data.update()
 x['env']['update_patch']();bpy.context.view_layer.update();controls.validate(rig,x['native_guard'])
 return {'frame':f,'gait_phase':p,'seat_error':matrix_error(rig.matrix_world,seat@x['rig0']),'finger_basis_error':max(matrix_error(rig.pose.bones[n].matrix_basis,x['base'][n]) for n in x['fingers'])}

def check(x,f,apply_pose=True):
 row=pose(x,f) if apply_pose else {'frame':f,'finger_basis_error':max(matrix_error(x['rig'].pose.bones[n].matrix_basis,x['base'][n]) for n in x['fingers'])}
 controls.validate(x['rig'],x['native_guard']);r=guard.inspect(x['rig']);row['native_arm_guard']=r
 lance=x['lance'];v,t=bulk_surface.surface(lance);v=np.array(v);t=np.array(t,dtype=np.int32);lo=v.min(0);hi=v.max(0);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);inv=np.array(lance.matrix_world.inverted());hits={};grips={};dg=bpy.context.evaluated_depsgraph_get()
 for ob in x['scene'].objects:
  if ob.type not in ['MESH','CURVE'] or ob.hide_render or ob==lance:continue
  ev=ob.evaluated_get(dg);bb=np.array([ev.matrix_world@Vector(p) for p in ev.bound_box])
  if np.any(bb.max(0)<lo) or np.any(bb.min(0)>hi):continue
  q,u=bulk_surface.surface(ob);q=np.array(q);u=np.array(u,dtype=np.int32)
  if not len(u):continue
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True));n=crossing_pairs(v,t,q,u,pairs)
  if n:
   pts=grip_contacts.points(v,t,q,u,pairs);local=pts@inv[:3,:3].T+inv[:3,3];region=(abs(local[:,2]-1.3333333333333333)<.080)&(np.linalg.norm(local[:,:2],axis=1)<.050)
   if any(k in ob.name for k in ['Arms','Glove','Gauntlet']) and len(pts) and region.all():grips[ob.name]=n
   else:hits[ob.name]=n
 axis=lance.matrix_world.to_3x3()@Vector((0,0,1));axis.normalize();row.update(weapon_surface_crossings=hits,intentional_grip_crossings=grips,lance_axis_world=list(axis),forward_alignment=float(axis.dot(Vector((0,-1,0)))),floor_m=float(lo[2]))
 row['failed']=bool(r['failures'] or hits or row['forward_alignment']<.94 or row['floor_m']<-.002 or row['finger_basis_error']>2e-5)
 return row

def main():
 x=prepare();s=x['scene'];cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,'hoplite-b');s.render.threads=2
 cam=gk.ensure_camera('Mameluke_R75_Forward_Lance_Gallop');rows=[]
 for f in [0,8,16,24]:
  row=check(x,f);rows.append(row)
  for view,d in [('game',(.65,1,-.57735)),('right',(1,0,-.20)),('front',(0,1,-.18))]:gk.aim_camera(cam,(-.1,-.35,1.4),d,5.5);gk.render_png(cam,O/'probe_correct_clock'/f'{view}_{f:02d}.png',(640,640))
  print('## forward gallop probe',f,'failed',row['failed'],'axis',row['lance_axis_world'],'guard',row['native_arm_guard']['failures'],'crossings',row['weapon_surface_crossings'],flush=True)
 (H/'probe.json').write_text(json.dumps({'sources':I['sources'],'checks':rows,'failed_samples':[r for r in rows if r['failed']],'gait_action':x['gait'].name,'gait_frames':list(x['gait'].frame_range),'derived_horse_surfaces':list(x['derived']),'author_review':'pending','installed':False},indent=2),encoding='utf-8')
if __name__=='__main__':main()
