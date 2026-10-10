"""R81 original native Horse_Walk, current mounted body and upright lance."""
from pathlib import Path
import json,sys,math,ast,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path.insert(0,str(H.parent/'design_r78'));import motion as baseline
old=baseline.old;err=old.matrix_error;sha=old.sha;CHAIN={'spine_01':.38,'spine_02':.24,'spine_03':.13,'neck_01':.12}
def ac_sig(ac):return [(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in ac.fcurves]
def pitch(m):
 up=m.to_3x3().col[2].normalized();return math.atan2(-up.y,up.z)
def prepare():
 assert sha(I['source_scene'])==I['source_sha256'];assert sha(I['gait_source'])==I['gait_sha256']
 for p,h in I['dependency_hashes'].items():assert sha(p)==h,p
 bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];saber=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];patch=bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap']
 meshes={o.name:old.c.mesh_hash(o) for o in s.objects if o.type=='MESH' and o!=patch};materials={m.name:old.c.material_hash(m) for m in bpy.data.materials};actions={a.name:ac_sig(a) for a in bpy.data.actions}
 for a in bpy.data.actions:a.use_fake_user=True
 for m in bpy.data.materials:m.use_fake_user=True
 anatomy=baseline.signature(rig);native_guard=json.loads(rig['cataphract_arm_guard_setup']);base={b.name:b.matrix_basis.copy() for b in rig.pose.bones};fingers=[n for n in base if any(t in n.lower() for t in ['thumb','index','middle','ring','pinky','finger'])];assert len(fingers)==40
 rig0=rig.matrix_world.copy();horse_world=horse.matrix_world.copy();horse0=horse.matrix_world@horse.pose.bones['Torso2'].matrix
 lance_rel=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@lance.matrix_world;saber_rel=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).inverted()@saber.matrix_world
 carry_profile=json.loads((H/'approved_carry_profile.json').read_text());assert carry_profile['approved_source_fails_absolute_vertical_gate'];carry_axis=Vector(carry_profile['axis_world'])
 for o in [rig,horse,lance,saber]:o.animation_data.action=None
 patch.data=patch.data.copy();patch.shape_key_clear()
 text=(H.parent/'design_r63/melee.py').read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='update_patch')
 torso=np.load('D:/CodexArt/shcde-mameluke-design/design_r51/investigate/mameluke_gallop.npz')['torso2'][0]
 env={'np':np,'Vector':Vector,'BVHTree':BVHTree,'body':bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'],'patch':patch,'horse':horse,'surface':old.bulk_surface.surface,'torso_ref':torso,'angles':np.linspace(-.86,.86,49),'ys':np.linspace(-.155,.34,41)}
 exec(compile(ast.get_source_segment(text,node),str(H.parent/'design_r63/melee.py'),'exec'),env)
 with bpy.data.libraries.load(I['gait_source'],link=False) as (a,b):b.actions=[I['action']];b.objects=['AnimalArmature']
 gait=b.actions[0];gait.use_fake_user=True;donor=b.objects[0]
 rest_error=max(err(horse.data.bones[n].matrix_local,donor.data.bones[n].matrix_local) for n in horse.data.bones.keys());assert rest_error<2e-6,rest_error
 assert {b.name:b.parent.name if b.parent else None for b in horse.data.bones}=={b.name:b.parent.name if b.parent else None for b in donor.data.bones}
 bpy.data.objects.remove(donor,do_unlink=True)
 assert list(gait.frame_range)==[0.,32.]
 source=[]
 for phase in np.arange(0,32.5,.5):
  horse.animation_data.action=gait;s.frame_set(int(phase),subframe=float(phase%1));bpy.context.view_layer.update()
  source.append(dict(phase=float(phase),horse_bases={b.name:b.matrix_basis.copy() for b in horse.pose.bones},seat=(horse.matrix_world@horse.pose.bones['Torso2'].matrix)@horse0.inverted()@rig0))
 horse.animation_data.action=None;mean_pitch=sum(pitch(z['seat']) for z in source[:-1])/64
 prop_states={o.name:{'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'hide_render':o.hide_render,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]} for o in s.objects if o.type in ['MESH','CURVE']}
 return locals()
def pose(x,z):
 rig=x['rig'];horse=x['horse'];x['s'].frame_set(1)
 for o in [rig,horse,x['lance'],x['saber']]:o.animation_data.action=None
 for n,m in z['horse_bases'].items():horse.pose.bones[n].matrix_basis=m
 for n,m in x['base'].items():rig.pose.bones[n].matrix_basis=m
 rig.matrix_world=z['seat'];bpy.context.view_layer.update();hip=rig.matrix_world@rig.pose.bones['pelvis'].matrix
 angle=-(pitch(z['seat'])-x['mean_pitch']);assert abs(math.degrees(angle))<10
 for n,w in CHAIN.items():
  b=rig.pose.bones[n];loc,rot,sc=b.matrix.decompose();axis=rig.matrix_world.to_quaternion().inverted()@Vector((1,0,0));b.matrix=Matrix.LocRotScale(loc,Quaternion(axis,angle*w)@rot,sc);bpy.context.view_layer.update()
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
 x['lance'].matrix_world=hand@x['lance_rel'];x['saber'].matrix_world=hip@x['saber_rel'];bpy.context.view_layer.update();x['env']['update_patch']();bpy.context.view_layer.update()
 return dict(phase=z['phase'],counter_pitch_deg=math.degrees(angle),hip_error=err(rig.matrix_world@rig.pose.bones['pelvis'].matrix,hip),protected_bones=max(err(rig.pose.bones[n].matrix_basis,m) for n,m in x['base'].items() if n not in CHAIN),palm_error=err(hand.inverted()@x['lance'].matrix_world,x['lance_rel']))
def check(x,z,apply=True):
 row=pose(x,z) if apply else dict(phase=z['phase']);rig=x['rig'];old.controls.validate(rig,x['native_guard'])
 ctx=dict(scene=x['s'],rig=rig,horse=x['horse'],lance=x['lance'],saber=x['saber'],loadout='lance',native_guard=x['native_guard'],selected=list(CHAIN),base=x['base'],horse0=x['horse0'],rig0=x['rig0'],grip=Vector((0,0,0)))
 row['equipped']=old.check(ctx,z['phase'],apply_pose=False);axis=(x['lance'].matrix_world.to_3x3()@Vector((0,0,1))).normalized();row['upright_lance_dot']=axis.z;row['approved_carry_alignment']=axis.dot(x['carry_axis'])
 for n in CHAIN:
  a=x['base'][n].decompose();b=rig.pose.bones[n].matrix_basis.decompose();assert err(a[0],b[0])<2e-5 and err(a[2],b[2])<2e-5,(n,'bone stretch/translation')
 row['failed']=bool(row['equipped']['failed'] or row['approved_carry_alignment']<.95 or row['upright_lance_dot']<x['carry_profile']['upward_dot']-.03 or max([row.get(k,0) for k in ['hip_error','protected_bones','palm_error']])>2e-5)
 return row
def main():
 x=prepare();rows=[]
 for z in x['source'][::8]:
  r=check(x,z);rows.append(r);print('## walking probe',z['phase'],'fail',r['failed'],r['equipped']['native_arm_guard']['failures'],r['equipped']['weapon_surface_crossings'],flush=True)
 (H/'probe.json').write_text(json.dumps(dict(checks=rows,failed=[r for r in rows if r['failed']],horse_rest_error=x['rest_error']),indent=2));assert not any(r['failed'] for r in rows)
 cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,6);old.rs.setup_lights(cfg,'hoplite-b');x['s'].render.threads=2;cam=old.gk.ensure_camera('Mameluke_R81_Walk_Lance')
 for z in x['source'][::16]:
  pose(x,z)
  for view,d in [('game',(.65,1,-.57735)),('right',(1,0,-.25)),('front',(0,1,-.18))]:old.gk.aim_camera(cam,(0,0,2.1),d,6.2);old.gk.render_png(cam,O/'probe'/f'{view}_{int(z["phase"]):02d}.png',(640,640))
 print('## walking probe rendered',flush=True)
if __name__=='__main__':main()
