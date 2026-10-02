"""Read the raw native cloth cache; inspect the current visible assembly."""
import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from candidate_scene import build,show,OUT,R,HERE,HIDE
from native_cloak import NativeCloak
p,armor,torso,cfg,fit,protected,poses=build();sc=p.st.sc;hc=p.cc.hc
native=NativeCloak(p,armor,torso,show,OUT);native.load_cache()
checks=[]
sets={'new_torso':[torso],
 'helmet':[p.st.helmet],
 'horse_body':[sc.horse_mesh],
 'horse_armor':armor.objects,
 'saddle':[p.st.tack],
 'rider_hands_legs':[o for o in p.st.body if o.name in ('Male_Peasant_Arms','Male_Peasant_Legs','Male_Peasant_Feet')],
 'shield':[p.shield.obj]}
for phase in range(1,13):
 native.display(phase)
 row={'phase':phase,'contacts':{}}
 for name,objects in sets.items():
  assert objects,name
  row['contacts'][name]=p.cc.crossings([native.ob],p.cc.tree_of(objects))
 q,t=hc.ac.world_mesh(native.ob);tree=BVHTree.FromPolygons(q,t,all_triangles=True)
 row['self_intersection_pairs']=sum(1 for a,b in tree.overlap(tree) if a<b and not set(t[a])&set(t[b]))
 checks.append(row)
 assert np.array_equal(poses[phase-1],np.array([list(map(list,b.matrix_basis)) for b in sc.rig.pose.bones]))
 print('## cloth evaluated contact check',row,flush=True)
(OUT/'attachment_checks.json').write_text(json.dumps({'samples':checks,'coverage':'12 complete mace idle poses; actual subdivided/thickened native cloak versus dense rendered surfaces','other_actions':'untested','rider_pose_drift':0},indent=2))
cam=hc.gk.ensure_camera('Cataphract_Varangian_Native_Cloak_Review')
cameras=json.loads((R/'art/cataphract/review/rest_idle_r1/manifest.json').read_text())['cameras']
def draw(name,facing,phase=1,close=False,team=None,before=False,native_size=False):
 native.display(phase)
 if before:
  show(p,armor,phase);native.ob.hide_render=True;torso.hide_render=True;p.cloak.obj.hide_render=False
  for old,state in fit['hidden_layers'].items():bpy.data.objects[old].hide_render=state
  bpy.data.objects['Male_Peasant_Arms'].modifiers['Covered_arm_underlayer_only'].show_viewport=False
  bpy.data.objects['Male_Peasant_Arms'].modifiers['Covered_arm_underlayer_only'].show_render=False
 if team is not None:
  p.cloak.tint(team);p.shield.tint(team);p.st.team_colour(team)
  for mat in torso.data.materials:
   if mat.get('team_colour'):
    node=next(n for n in mat.node_tree.nodes if n.type=='VECT_MATH' and n.operation=='MULTIPLY')
    node.inputs[1].default_value=team
 sc.tt.rotation_euler.z=hc.facing_turn(facing);bpy.context.view_layer.update()
 if close:target=sc.rig.matrix_world@sc.rig.pose.bones['spine_03'].head;ortho=1.45
 else:target=Vector(cameras[str(facing)]['target']);ortho=cameras[str(facing)]['ortho']
 hc.gk.aim_camera(cam,target,Vector(hc.GAME_DIR),ortho);bpy.context.view_layer.update()
 path=OUT/'frames'/f'{name}.png';path.parent.mkdir(exist_ok=True)
 pixels=round(ortho*57.37) if native_size else 640
 hc.gk.render_png(cam,path,(pixels,pixels));print('## rendered',name,flush=True)
 if before:
  native.ob.hide_render=False;torso.hide_render=False;p.cloak.obj.hide_render=True
  bpy.data.objects['Male_Peasant_Arms'].modifiers['Covered_arm_underlayer_only'].show_viewport=True
  bpy.data.objects['Male_Peasant_Arms'].modifiers['Covered_arm_underlayer_only'].show_render=True
for facing in (3,5,7,4):draw(f'torso_f{facing}',facing,close=True)
if '--probe' not in sys.argv:
 for facing in range(8):draw(f'full_f{facing}',facing)
 for phase in range(1,13):
  for facing in (6,0):draw(f'idle_{phase:02d}_f{facing}',facing,phase)
 draw('team_blue',4,close=True,team=(.08,.20,.65))
 draw('team_red',4,close=True,team=(.78,.11,.11))
 draw('native_red',4,team=(.78,.11,.11),native_size=True)
 draw('native_blue',4,team=(.08,.20,.65),native_size=True)
 for facing in (3,7):draw(f'before_torso_f{facing}',facing,close=True,before=True)
 native.display(1)
 for mat in torso.data.materials:
  if mat.get('team_colour'):
   node=next(n for n in mat.node_tree.nodes if n.type=='VECT_MATH' and n.operation=='MULTIPLY');node.inputs[1].default_value=(.78,.11,.11)
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'_work/cataphract_varangian_native_cloak_PROOF.blend'))
 manifest={'sources':{str(x.relative_to(R)):hashlib.sha256(x.read_bytes()).hexdigest() for x in HERE.glob('*.py')},
  'unit_fingerprint':p.fingerprint,'native_physics':native.report,'fit':fit,'protected_geometry':protected,
  'scope':'Varangian rider torso and native Blender cloak; source horse, rider joints and hands unchanged',
  'render':{'engine':'CYCLES','samples':8,'lighting':cfg['lighting']['preset'],'pixels':640},'author_review':'pending','installed':False}
 (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('## completed native cloak review',flush=True)
