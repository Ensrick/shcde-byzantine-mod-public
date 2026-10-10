"""Complete native mounted idle on current appearance; original hands/guards."""
from pathlib import Path
import ast,json,sys,math,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
I=json.loads((H/'intake.json').read_text());O=Path(I['output'])
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(H.parent/'design_r67'),str(H.parent/'design_r70'),str(R/'art/cataphract/review/shield_collision_r71')]
import common as c,controls,guard,gear_kit as gk,render_sprites as rs,bulk_surface
from contact_geometry import crossing_pairs
import grip_contacts
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def freeze():
 for ref in I['sources'].values():assert sha(ref['scene'])==ref['sha256']
 for p,v in I['dependency_hashes'].items():assert sha(p)==v,p
def matrix_error(a,b):return float(np.max(np.abs(np.array(a)-np.array(b))))
def interp(values,p):
 i=int(math.floor(p));u=p-i;a=Matrix(values[i%len(values)]);b=Matrix(values[(i+1)%len(values)])
 la,qa,sa=a.decompose();lb,qb,sb=b.decompose();return Matrix.LocRotScale(la.lerp(lb,u),qa.slerp(qb,u),sa.lerp(sb,u))

def prepare(loadout):
 freeze();bpy.ops.wm.open_mainfile(filepath=I['sources']['static_pose']['scene']);scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
 static_rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];static_horse=bpy.data.objects['AnimalArmature']
 base={b.name:b.matrix_basis.copy() for b in static_rig.pose.bones};rest={b.name:b.bone.matrix_local.copy() for b in static_rig.pose.bones}
 rig0=static_rig.matrix_world.copy();horse_basis={b.name:b.matrix_basis.copy() for b in static_horse.pose.bones}
 horse0=static_horse.matrix_world@static_horse.pose.bones['Torso2'].matrix
 h=static_rig.matrix_world@static_rig.pose.bones['hand_r'].matrix;p=static_rig.matrix_world@static_rig.pose.bones['pelvis'].matrix
 old_sword=Matrix(json.loads((H.parent/'design_r42/manifest.json').read_text())['variants'][0]['old_sword_world'])
 saber_rel=h.inverted()@old_sword if loadout=='saber' else p.inverted()@bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'].matrix_world
 lance_rel=h.inverted()@bpy.data.objects['Mameluke_Arabic_Lance_R42'].matrix_world
 # R42 explicitly calibrated the unchanged palm at shaft station.65. R67
 # corrected the common leather sleeve to1.333333m. Preserve that same palm
 # point/axis by translating the intact pole, never moving or deforming fingers.
 palm=lance_rel@Vector((0,0,.65));lance_rel.translation=palm-lance_rel.to_3x3()@Vector((0,0,1.3333333333333333))
 assert static_horse.animation_data.action.name=='Idle'
 native_name=static_horse.animation_data.action.name
 # Freeze the actual entire native action before loading the appearance scene.
 native_action_signature=[(f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]) for f in static_horse.animation_data.action.fcurves]
 bpy.ops.wm.open_mainfile(filepath=I['sources']['appearance']['scene']);scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
 for name,m in rest.items():assert matrix_error(rig.data.bones[name].matrix_local,m)<2e-6,name
 fingers=[n for n in base if any(x in n.lower() for x in ['thumb','index','middle','ring','pinky','finger'])];assert len(fingers)>=20
 assert max(matrix_error(rig.pose.bones[n].matrix_basis,base[n]) for n in fingers)<2e-6
 original_meshes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
 original_materials={m.name:c.material_hash(m) for m in bpy.data.materials}
 protected_actions={a.name:[(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves] for a in bpy.data.actions}
 for a in bpy.data.actions:a.use_fake_user=True
 rig.animation_data.action=None;horse.animation_data.action=None
 with bpy.data.libraries.load(I['sources']['static_pose']['scene'],link=False) as (a,b):b.actions=[native_name]
 idle=b.actions[0];idle.use_fake_user=True;assert [(f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]) for f in idle.fcurves]==native_action_signature
 native_guard=json.loads(rig['cataphract_arm_guard_setup'])
 saber=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];lance=bpy.data.objects['Mameluke_Arabic_Lance_R42']
 saber.animation_data.action=None;saber.parent=None;lance.parent=None
 for m in saber.modifiers:
  if m.type=='NODES':m.show_viewport=m.show_render=(loadout=='lance')
 saber.hide_render=False;lance.hide_render=loadout!='lance'
 # Only the previously corrected32-vertex sleeve changes from the older hidden
 # lance in the appearance source. Copy the actual accepted reference values.
 with bpy.data.libraries.load(I['sources']['lance_reference']['scene'],link=False) as (a,b):
  inv=json.loads((H/'inventory.json').read_text());name='Mameluke_Arabic_Lance_R42'
  # The mesh datablock is resolved from its actual source object in a separate read.
  b.objects=[name]
 donor=b.objects[0];idx=sorted({v for p in lance.data.polygons if p.material_index==3 for v in p.vertices});assert len(idx)==32
 before=np.array([v.co[:] for v in lance.data.vertices]);target=np.array([v.co[:] for v in donor.data.vertices]);assert before.shape==target.shape
 other=sorted(set(range(len(before)))-set(idx));assert np.array_equal(before[other],target[other])
 for j in idx:lance.data.vertices[j].co=donor.data.vertices[j].co
 lance.data.update();bpy.data.objects.remove(donor,do_unlink=True)
 corrected_lance_hash=c.mesh_hash(lance)
 patch=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap'];patch.data=patch.data.copy();patch.shape_key_clear()
 raw=R.parent/'shcde-mameluke-design/art/mameluke/design_r63/melee.py'
 text=raw.read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='update_patch')
 frame_ref=Path('D:/CodexArt/shcde-mameluke-design/design_r51/investigate/mameluke_gallop.npz')
 env={'np':np,'Vector':Vector,'BVHTree':BVHTree,'body':bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'],'patch':patch,'horse':horse,'surface':bulk_surface.surface,'torso_ref':np.load(frame_ref)['torso2'][0],'angles':np.linspace(-.86,.86,49),'ys':np.linspace(-.155,.34,41)}
 exec(compile(ast.get_source_segment(text,node),str(raw),'exec'),env)
 motion=json.loads(Path(I['idle_motion']).read_text());selected=list(motion['samples'])
 assert len(selected)==5
 for n in selected:assert matrix_error(rig.data.bones[n].matrix_local,Matrix(motion['selected_rest'][n]))<2e-6
 grip=Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local'])
 start_objects={o.name:c.state(o) for o in scene.objects}
 return locals()

def pose(x,f):
 s=x['scene'];rig=x['rig'];horse=x['horse'];t=(f/40)%3.6
 body_f=30*(.5-.5*math.cos(2*math.pi*t/1.8));head_f=30*(.5-.5*math.cos(2*math.pi*t/3.6))
 horse.animation_data.action=x['idle']
 for n,m in x['horse_basis'].items():horse.pose.bones[n].matrix_basis=m
 s.frame_set(int(head_f),subframe=head_f%1);bpy.context.view_layer.update();head={n:horse.pose.bones[n].matrix_basis.copy() for n in ['Neck1','Neck2','Neck3','Head']}
 s.frame_set(int(body_f),subframe=body_f%1);bpy.context.view_layer.update();body={b.name:b.matrix_basis.copy() for b in horse.pose.bones}
 horse.animation_data.action=None
 for n,m in body.items():horse.pose.bones[n].matrix_basis=head.get(n,m)
 for n,m in x['base'].items():rig.pose.bones[n].matrix_basis=m
 for n in x['selected']:
  values=x['motion']['samples'][n];rig.pose.bones[n].matrix_basis=interp(values,12*t/3.6)@Matrix(values[0]).inverted()@x['base'][n]
 bpy.context.view_layer.update();seat=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@x['horse0'].inverted();rig.matrix_world=seat@x['rig0'];bpy.context.view_layer.update()
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;hip=rig.matrix_world@rig.pose.bones['pelvis'].matrix
 x['saber'].matrix_world=(hand if x['loadout']=='saber' else hip)@x['saber_rel'];x['lance'].matrix_world=hand@x['lance_rel']
 bpy.context.view_layer.update();x['env']['update_patch']();bpy.context.view_layer.update()
 controls.validate(rig,x['native_guard'])
 protected=max(matrix_error(rig.pose.bones[n].matrix_basis,m) for n,m in x['base'].items() if n not in x['selected'])
 assert protected<2e-6,protected
 return {'frame':f,'horse_body_frame':body_f,'horse_head_frame':head_f,'protected_limb_finger_basis_error':protected,'seat_matrix_error':matrix_error(rig.matrix_world,seat@x['rig0'])}

def check(x,f,apply_pose=True):
 if apply_pose:row=pose(x,f)
 else:
  controls.validate(x['rig'],x['native_guard'])
  protected=max(matrix_error(x['rig'].pose.bones[n].matrix_basis,m) for n,m in x['base'].items() if n not in x['selected'])
  seat=(x['horse'].matrix_world@x['horse'].pose.bones['Torso2'].matrix)@x['horse0'].inverted()
  row={'frame':f,'protected_limb_finger_basis_error':protected,'seat_matrix_error':matrix_error(x['rig'].matrix_world,seat@x['rig0'])}
  assert protected<2e-5,row
  assert row['seat_matrix_error']<2e-5,row
 r=guard.inspect(x['rig']);row['native_arm_guard']=r
 weapon=x['saber'] if x['loadout']=='saber' else x['lance'];v,tri=bulk_surface.surface(weapon);v=np.array(v);tri=np.array(tri,dtype=np.int32)
 tree=BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True);lo=v.min(0);hi=v.max(0);hits={};grips={}
 inv=np.array(weapon.matrix_world.inverted());dg=bpy.context.evaluated_depsgraph_get()
 for o in x['scene'].objects:
  if o.type not in ['MESH','CURVE'] or o.hide_render or o==weapon:continue
  ev=o.evaluated_get(dg);bounds=np.array([ev.matrix_world@Vector(p) for p in ev.bound_box])
  if np.any(bounds.max(0)<lo) or np.any(bounds.min(0)>hi):continue
  q,t=bulk_surface.surface(o);q=np.array(q);t=np.array(t,dtype=np.int32)
  if not len(t):continue
  pairs=tree.overlap(BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True));n=crossing_pairs(v,tri,q,t,pairs)
  if n:
   points=grip_contacts.points(v,tri,q,t,pairs);local=points@inv[:3,:3].T+inv[:3,3]
   # Permit intentional hand-grip surface crossings only in the calibrated
   # small grip region and hand/arm skinned objects, never armor or other kit.
   hand_object=any(k in o.name for k in ['Arms','Gauntlet','Glove'])
   grip_region=(np.linalg.norm(local-np.array(x['grip']),axis=1)<.065) if x['loadout']=='saber' else ((abs(local[:,2]-1.3333333333333333)<.080)&(np.linalg.norm(local[:,:2],axis=1)<.050))
   if hand_object and len(points) and grip_region.all():grips[o.name]=n
   else:hits[o.name]=n
 row['weapon_surface_crossings']=hits;row['intentional_measured_grip_crossings']=grips
 row['weapon_floor_m']=float(v[:,2].min());row['failed']=bool(r['failures'] or hits or row['weapon_floor_m']<-.002)
 return row

def main():
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];loadout=next((a.split('=')[1] for a in args if a.startswith('loadout=')),'saber');assert loadout in ['saber','lance']
 x=prepare(loadout);x['loadout']=loadout;folder=O/loadout;folder.mkdir(parents=True,exist_ok=True)
 cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,6);rs.setup_lights(cfg,'hoplite-b');x['scene'].render.threads=2
 cam=gk.ensure_camera('Mameluke_R74_Relaxed_'+loadout)
 rows=[]
 for f in [0,36,72,108,144]:
  row=check(x,f);rows.append(row)
  for view,d in [('game',(.65,1,-.57735)),('right',(1,0,-.25)),('back',(-.7,-.7,-.25))]:
   before={o.name:{b.name:b.matrix.copy() for b in o.pose.bones} for o in [x['rig'],x['horse']]}
   gk.aim_camera(cam,(0,0,1.5),d,4.9);gk.render_png(cam,folder/f'probe_{view}_{f:03d}.png',(640,640))
   bpy.context.view_layer.update();assert max(matrix_error(o.pose.bones[n].matrix,m) for o in [x['rig'],x['horse']] for n,m in before[o.name].items())<2e-6,'Render reset motion'
  print('## equipped native relaxed probe',loadout,f,'failed',row['failed'],flush=True)
 result={'loadout':loadout,'intake_sha256':sha(H/'intake.json'),'checks':rows,'failed_samples':[r for r in rows if r['failed']],'finger_count':len(x['fingers']),'motion_source':'Existing mounted rider relative spine/head samples, native original horse Idle; not human rider mocap','frame_ref_sha256':sha(x['frame_ref']),'source_recipe_sha256':sha(x['raw']),'installed':False}
 (H/(loadout+'_probe.json')).write_text(json.dumps(result,indent=2),encoding='utf-8');freeze()
 print('## probe finished',loadout,len(result['failed_samples']),flush=True)
if __name__=='__main__':main()
