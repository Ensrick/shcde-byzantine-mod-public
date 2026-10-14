"""Bake a complete separate guarded look-around rest action from the R104 bank."""
from pathlib import Path
import sys,json,math,importlib.util
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import pose as p
spec=importlib.util.spec_from_file_location('r106_contacts',H/'contacts.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r106');O.mkdir(parents=True,exist_ok=True)
out=O/'Mameluke_R106_Lamellar_Look_Around_Saber.blend';assert not out.exists()
x=p.open_source();r=x['r'];before=p.a.snapshot();values=json.loads((H/'arm_fit_final.json').read_text(encoding='utf-8'))['native_guarded_arm'];N=p.NAMES;rigs=N[:2];phases=np.arange(1,289.1,.5)
names={n:list(bpy.data.objects[n].pose.bones.keys()) for n in rigs};fingers=[n for n in names[p.a.ACTOR] if any(t in n.lower() for t in ['thumb','index','middle','ring','pinky','finger'])];assert len(fingers)==40
source=[]
for phase in phases:
 source_frame=1+(float(phase)-1)%144;p.a.frame(source_frame)
 source.append({'basis':{n:np.array([b.matrix_basis for b in bpy.data.objects[n].pose.bones],np.float32) for n in rigs},'world':{n:np.array(bpy.data.objects[n].matrix_world,np.float32) for n in N}})
candidate_actions={}
for n in N:
 ob=bpy.data.objects[n];action=bpy.data.actions.new('Mameluke_R106_Look_Around_'+n);action.use_fake_user=True;ob.animation_data.action=action;candidate_actions[n]=action
scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=289;scene.render.fps=40;scene.render.fps_base=1
scope=c.install_cuff_scope();previous={};expected=[];samples=[]
allowed=set(p.a.CHAIN)|set(x['profile']['controls'].values())
for i,(phase,raw) in enumerate(zip(phases,source)):
 for n in N:bpy.data.objects[n].animation_data.action=None
 p.a.frame(float(phase))
 for n in rigs:
  ob=bpy.data.objects[n]
  for name,matrix in zip(names[n],raw['basis'][n]):ob.pose.bones[name].matrix_basis=Matrix(matrix)
 for n in N:bpy.data.objects[n].matrix_world=Matrix(raw['world'][n])
 bpy.context.view_layer.update();seconds=(float(phase)-1)/40;p.apply_edit(x,seconds,values)
 p.a.controls.validate(r,x['profile'])
 # Reject requests outside the unchanged native bounds, including before clamp.
 for key,(lo,hi) in x['profile']['limits_deg'].items():
  pb=r.pose.bones[x['profile']['controls'][key]]
  assert all(a0-1e-4<=math.degrees(v)<=b0+1e-4 for v,a0,b0 in zip(pb.rotation_euler,lo,hi)),(key,pb.rotation_euler)
 err=max(p.a.err(b.matrix_basis,raw['basis'][p.a.ACTOR][j]) for j,b in enumerate(r.pose.bones) if b.name not in allowed);assert err<2e-5,('Unexpected full-body/finger edit',phase,err)
 assert max(p.a.err(b.matrix_basis,raw['basis'][p.a.HORSE][j]) for j,b in enumerate(bpy.data.objects[p.a.HORSE].pose.bones))<2e-5
 assert max(p.a.err(b.location,Matrix(raw['basis'][p.a.ACTOR][j]).translation) for j,b in enumerate(r.pose.bones))<2e-5,'Joint detached'
 assert max(p.a.err(b.scale,Matrix(raw['basis'][p.a.ACTOR][j]).decompose()[2]) for j,b in enumerate(r.pose.bones))<2e-5,'Joint scaled'
 sword_floor=float(p.a.surface(x['w'])[:,2].min());assert sword_floor>.02
 mount_err=p.a.err((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@x['w'].matrix_world,x['mount']);assert mount_err<2e-5
 row={'frame':float(phase),'unchanged_source_bases_error':err,'original_palm_relative_socket_error':mount_err,'saber_floor_m':sword_floor}
 if i%16==0:
  row['cuff_contacts']=c.cuff_contacts(scope);assert row['cuff_contacts'][c.f.CUFF]['crossings']==0,('New metal/hand collision',row)
 if i%32==0:
  row['saber_contacts']=c.saber_contacts(x);assert all(q['intentional_original_hand_grip'] for q in row['saber_contacts']),('New saber collision',row)
 expected.append({'basis':{n:np.array([b.matrix_basis for b in bpy.data.objects[n].pose.bones],np.float32) for n in rigs},'posed':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones],np.float32) for n in rigs},'world':{n:np.array(bpy.data.objects[n].matrix_world,np.float32) for n in N}});samples.append(row)
 for n in N:
  ob=bpy.data.objects[n];ob.animation_data.action=candidate_actions[n];p.a.key(ob,float(phase),previous)
  if ob.type=='ARMATURE':
   for b in ob.pose.bones:p.a.key(b,float(phase),previous)
 if i%64==0:print('## complete source-based candidate',phase,seconds,flush=True)
c.remove_cuff_scope(scope)
for n in N:
 for curve in bpy.data.objects[n].animation_data.action.fcurves:
  for key in curve.keyframe_points:key.interpolation='LINEAR'
seam=max(p.a.err(expected[0][field][n],expected[-1][field][n]) for field in ['basis','posed','world'] for n in expected[0][field]);assert seam<2e-5,('Loop mismatch',seam)
def audit_saved():
 scope=c.install_cuff_scope();rows=[]
 for i,(phase,want) in enumerate(zip(phases,expected)):
  p.a.frame(float(phase));entry={'frame':float(phase),'basis_error':max(p.a.err(np.array([b.matrix_basis for b in bpy.data.objects[n].pose.bones]),want['basis'][n]) for n in rigs),'posed_error':max(p.a.err(np.array([b.matrix for b in bpy.data.objects[n].pose.bones]),want['posed'][n]) for n in rigs),'world_error':max(p.a.err(bpy.data.objects[n].matrix_world,want['world'][n]) for n in N),'original_hand_socket_error':p.a.err((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@x['w'].matrix_world,x['mount'])}
  assert max(v for k,v in entry.items() if k!='frame')<2e-5,entry
  p.a.controls.validate(r,x['profile'])
  if i%16==0:
   entry['cuff_contacts']=c.cuff_contacts(scope);assert entry['cuff_contacts'][c.f.CUFF]['crossings']==0
  if i%32==0:
   entry['saber_contacts']=c.saber_contacts(x);assert all(q['intentional_original_hand_grip'] for q in entry['saber_contacts'])
  rows.append(entry)
  if i%96==0:print('## saved complete action',phase,flush=True)
 c.remove_cuff_scope(scope);return rows
# Snapshot after temporary attributes are removed; original data/action hashes
# are retained, only the four candidate action datablocks are new.
protected=p.a.verify_protected(before);p.a.frame(1)
scene['Mameluke_R106_scope']='Separate7.2s source-based mounted rest idle; coordinated look right/pause/left/pause, native guarded saber down. Original wardrobe/hand and accepted actions retained.'
scene['Mameluke_R106_author_review']='pending';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=p.a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));x['r']=r=bpy.data.objects[p.a.ACTOR];x['w']=bpy.data.objects[p.a.SWORD];x['sh']=bpy.data.objects[p.a.SHIELD];replay=audit_saved();p.a.verify_protected(before)
assert p.a.g.sha(p.SOURCE['scene'])==p.SOURCE['scene_sha256']
receipt={'scene':str(out),'scene_sha256':digest,'appearance_source':{'scene':p.SOURCE['scene'],'sha256':p.SOURCE['scene_sha256']},'motion_source':p.SOURCE['motion_source'],'source_approved_action':'../design_r104/AUTHOR_APPROVAL_2026-10-13.json','frames':[1,289],'fps':40,'duration_seconds':7.2,'source_period_frames':144,'source_horse_cycles':2,'operation':'Full original R104 actor/horse motion sampled, restored and retained. Additive coordinated spine/neck/head look-around with holds; guarded full right arm fitted together, tiny elbow breathing. Original rigid palm-relative saber and forearm-relative shield sockets. All original assets/actions retained.','protected':protected,'loop_basis_posed_world_error':seam,'candidate_checks':samples,'saved_reopened_checks':replay,'limits':'577 half-frame motion/seat/hand/joint checks before save and577 after reopen;37 fixed cuff samples and19 complete saber-vs-visible-mesh surface samples per pass. Known inherited lining and original underarm opening remain OPEN; not continuous/all-body or game validation. Demonstration horse coat remains nonfinal.','author_review':'pending','installed':False}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('## new complete saved rest action',digest,flush=True)
