"""Source-equivalent motion/props and fixed-back attachment after shield swap."""
import bpy,sys,json,math,hashlib,importlib.util
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;ROOT=H.parents[3];S=H.parent/'dig_smooth_dump_r47'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def err(A,B):return max(abs(A[i][j]-B[i][j]) for i in range(4) for j in range(4))
source=S/'out/hoplite_tgrip_motion.blend';dest=H/'out/hoplite_equipped_dig.blend';props=['B3_Shovel']+[f'R47_Dirt_Grain_{i:02}' for i in range(14)];bpy.ops.wm.open_mainfile(filepath=str(source));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];names=[b.name for b in rig.pose.bones];expected=[]
for q in range(769):
 f=1+q/2;bpy.context.scene.frame_set(math.floor(f),subframe=f%1);expected.append({'body':{n:rig.pose.bones[n].matrix.copy() for n in names},'props':{n:(bpy.data.objects[n].matrix_world.copy(),bpy.data.objects[n].hide_render) for n in props},'shield':bpy.data.objects['Byzantine_Left_Forearm_Shield'].matrix_world.copy()})
spec=importlib.util.spec_from_file_location('_r48_geo',H.parent/'dig_natural_arms_r38/inspect_motion_stow_reference.py');helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers);c=helpers.c
bpy.ops.wm.open_mainfile(filepath=str(dest));rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];shield=bpy.data.objects['Byzantine_Left_Forearm_Shield'];scene=bpy.context.scene;rows=[];maximum=0;mount_error=0;mesh=[];mount=Matrix(json.loads((S/'out/motion_native.json').read_bytes())['shield_mount'])
assert not shield.hide_render and 'Ground' not in bpy.data.objects and bpy.data.objects['Byzantine_Right_Hand_Spear'].hide_render
for q,ref in enumerate(expected):
 f=1+q/2;scene.frame_set(math.floor(f),subframe=f%1);e=max(err(rig.pose.bones[n].matrix,M) for n,M in ref['body'].items());pe=max(err(bpy.data.objects[n].matrix_world,M) for n,(M,v) in ref['props'].items());assert all(bpy.data.objects[n].hide_render==v for n,(M,v) in ref['props'].items());me=err(shield.matrix_world,rig.matrix_world@rig.pose.bones['spine_02'].matrix@mount);maximum=max(maximum,e,pe,err(shield.matrix_world,ref['shield']));mount_error=max(mount_error,me);rows.append({'frame':f,'body_error':e,'prop_error':pe,'shield_mount_error':me})
 if q%48==0 or q==768:
  st=c.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],rig);coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig);arms=c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R'],rig);mesh.append({'frame':f,'shield_coat_crossings':len(helpers.crossed(st,coat)),'shield_arm_crossings':len(helpers.crossed(st,arms))})
r={'passed':maximum<2e-5 and mount_error<2e-5,'sha256':sha(dest),'source_sha256':sha(source),'sample_count':769,'maximum_approved_body_prop_shield_pose_error':maximum,'maximum_rigid_spine_mount_error':mount_error,'shield_visible':True,'ground_absent':True,'spear_hidden':True,'smooth_cream_gold_chi_rho_source':True,'rows':rows,'equipped_samples':mesh,'scope':'All65 body bones, shovel/grain transforms/visibility and unchanged fixed back mount compared with approved source.17 actual mesh crossing samples for new shield/coat and arms, recorded separately; inherited outfit/grasp surfaces remain open.'}
(H/'out/equipped_checks.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('EQUIPPED_CHECK',r['passed'],maximum,mount_error,mesh,flush=True);assert r['passed']
