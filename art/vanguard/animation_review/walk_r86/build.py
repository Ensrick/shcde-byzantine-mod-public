"""Complete grounded walk with current outfit and relaxed equipped upper body."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE.parent/'shield_wrist_r85/manifest.json').read_text());assert h.sha(bpy.data.filepath)==m['sha256']
src=json.loads((HERE/'source_capture.json').read_text());assert h.sha(src['walk']['scene'])==src['walk']['sha256'];assert h.sha(src['relaxed']['scene'])==src['relaxed']['sha256']
rig=bpy.data.objects[m['rig']];ps=rig.pose.bones;scene=bpy.context.scene
geometry={n:h.geometry_signature(bpy.data.objects[n]) for n in m['geometry']}
rig.animation_data_clear();root=bpy.data.objects['Shared_Humanoid_Height'];root.rotation_euler.z=0;bpy.context.view_layer.update()
rest={n:Matrix(v) for n,v in src['relaxed']['matrices'].items() if n in ps}
order=sorted(ps,key=lambda p:len(p.parent_recursive))
def put(mats):
 for p in order:
  if p.name in mats:
   p.matrix=mats[p.name]
   # Global pose setters need the already-evaluated parent, especially after
   # changing from the throwing rig to the original relaxed carry hierarchy.
   bpy.context.view_layer.update()
 bpy.context.view_layer.update()
put(rest)
fingers={n:p.rotation_quaternion.copy() for n,p in ps.items() if n.startswith(('thumb_','index_','middle_','ring_','pinky_'))}
# Native R55 solved rest matrices become equivalent original deformation bases.
base={n:(p.rotation_quaternion.copy(),p.location.copy(),p.scale.copy()) for n,p in ps.items()}
leg_names={'root','pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r','ball_leaf_l','ball_leaf_r'}
ref={n:Matrix(v) for n,v in src['walk']['rows'][0]['matrices'].items()}
def basis(n,matrices):
 b=rig.data.bones[n];p=b.parent
 return b.matrix_local.inverted()@p.matrix_local@matrices[p.name].inverted()@matrices[n] if p else b.matrix_local.inverted()@matrices[n]
reference={n:basis(n,ref).decompose() for n in ref if n in ps}
shield=bpy.data.objects['Vanguard_Kite_Shield'];sword=bpy.data.objects['Vanguard_Sword']
for obj in (shield,sword):obj.animation_data_clear()
# Carry fittings are the author's approved R37 rest fittings, independently of
# the R85 throwing-arm placement. Keep all meshes/materials intact.
for name in ('Vanguard_Sword','Vanguard_Kite_Shield'):
 bpy.data.objects[name].matrix_world=Matrix(src['relaxed']['prop_matrices'][name])
bpy.context.view_layer.update();shield_local=shield.matrix_basis.copy();sword_local=sword.matrix_basis.copy()
for name in ('Vanguard_Javelin_Throw','Vanguard_Sword_Sheathed','Vanguard_Javelin_Left_A','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'):
 o=bpy.data.objects[name];o.animation_data_clear();o.hide_render=True;o.hide_viewport=True
for obj in (shield,sword):obj.hide_render=False;obj.hide_viewport=False
keys={};last={};records=[]
for row in src['walk']['rows']:
 f=1+row['time']*2.5;matrices={n:Matrix(v) for n,v in row['matrices'].items()}
 for n,p in ps.items():
  q,l,s=base[n];q=q.copy();l=l.copy();s=s.copy()
  if n in leg_names:l,q,s=basis(n,matrices).decompose()
  elif n in ('spine_01','spine_02','spine_03','clavicle_l','clavicle_r'):
   dl,dq,ds=basis(n,matrices).decompose();delta=reference[n][1].inverted()@dq
   q=q@Quaternion().slerp(delta,.35 if n.startswith('spine') else .1)
  if n in fingers:q=fingers[n].copy()
  p.rotation_quaternion=q;p.location=l;p.scale=s
 bpy.context.view_layer.update()
 # Actual evaluated padded forearm (not the smaller skin) intersects the new
 # cuirass in the inherited R37 carry. Five degrees clears the calibrated pose;
 # six still clips during the second step; eight clears the measured peak.
 # Nine supplies a small margin through the gait. Move the whole shoulder chain.
 p=ps['upperarm_l'];location=p.head.copy();rotation=Quaternion((0,1,0),math.radians(-9)).to_matrix()@p.matrix.to_3x3().normalized();p.matrix=Matrix.Translation(location)@rotation.to_4x4();bpy.context.view_layer.update()
 # R85 anatomical definition: actual wrist-to-knuckle, never the misleading bind.
 hand=ps['hand_l'];wrist=hand.head.copy();fore=(wrist-ps['lowerarm_l'].head).normalized();knuckle=(ps['middle_01_l'].head-wrist).normalized()
 rot=knuckle.rotation_difference(fore).to_matrix()@hand.matrix.to_3x3().normalized();hand.matrix=Matrix.Translation(wrist)@rot.to_4x4();bpy.context.view_layer.update()
 for n,p in ps.items():
  q=p.rotation_quaternion.copy()
  if n in last:q.make_compatible(last[n])
  last[n]=q.copy()
  for field,vals in [('rotation_quaternion',q),('location',p.location),('scale',p.scale)]:
   for i,v in enumerate(vals):keys.setdefault((f'pose.bones["{n}"].{field}',i),[]).extend((f,float(v)))
 records.append({'frame':f,'forearm_knuckle_deg':math.degrees(fore.angle(ps['middle_01_l'].head-wrist))})
action=h.c.ac.write_keys('Vanguard_R86_Relaxed_Sword_Walk',rig,keys);h.c.ac.play(rig,action)
scene.frame_start=1;scene.frame_end=81;scene.render.fps=60;scene.frame_set(1);bpy.context.view_layer.update()
assert all(h.geometry_signature(bpy.data.objects[n])==v for n,v in geometry.items())
out=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-walk-r86');out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_walk_r86.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
manifest={'scene':str(dest),'sha256':h.sha(dest),'rig':rig.name,'action':action.name,'source_scene':m['scene'],'source_sha256':m['sha256'],'motion_sources':{'carry':src['relaxed'],'walk':{k:v for k,v in src['walk'].items() if k!='rows'}},'frames':[1,81],'fps':60,'duration_seconds':80/60,'geometry':geometry,'fingers':{n:list(q) for n,q in fingers.items()},'raw_render_root':str(out),'status':'New sword walk candidate; complete equipped inspection pending','author_review':'pending','installed_in_game':False,'native_export_migration_done':False,'scope':'Gait review only; current original meshes/materials/fists unchanged. Relaxed equipped upper body; complete source pelvis/legs. R85 throw scene remains immutable.','shield_mount': [list(r) for r in shield_local],'sword_mount':[list(r) for r in sword_local],'construction_rows':records}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('## R86 complete sword walk saved',str(dest),flush=True)
