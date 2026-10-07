"""Correct actual spare axes in the unchanged independently animated throw."""
import bpy,json,hashlib,sys,os
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=json.loads((AR/'shield_wrist_r85/manifest.json').read_text());grip=json.loads((AR/'javelin_palm_r105/manifest.json').read_text());approval=json.loads((AR/'javelin_palm_r105/approval.json').read_text())
assert sha(bpy.data.filepath)==source['sha256'] and approval['state']=='3D-APPROVED' and approval['sha256']==grip['sha256']
rig=bpy.data.objects[source['rig']];ac.play(rig,bpy.data.actions[source['action']]);scene=bpy.context.scene;frames=[scene.frame_start,scene.frame_end];samples=[frames[0]+i*.125 for i in range((frames[1]-frames[0])*8+1)];spares=list(grip['palm_fit']['changes']);data={n:[] for n in spares};floor_raises={n:0. for n in spares}
for f in samples:
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();hand=rig.matrix_world@rig.pose.bones['hand_l'].matrix
 for n in spares:
  o=bpy.data.objects[n];assert o.parent_bone=='hand_l' and not o.constraints;relative=hand.inverted()@o.matrix_world;declared=grip['palm_fit']['changes'][n];point=Vector(declared['mesh_axis_point']);axis=relative.to_3x3().col[2].normalized();target=Vector(declared['target_in_original_hand']);error=target-relative@point;delta=error-axis*error.dot(axis)
  # Fit each original source-phase shaft, not an object-origin proxy or the
  # fixed R105 idle transform. Preserve every source rotation/scale curve.
  relative.translation+=delta;world=hand@relative;world_axis=world.to_3x3().col[2].normalized();assert world_axis.z>.2
  floor=min((world@v.co).z for v in o.data.vertices);floor_raises[n]=max(floor_raises[n],(.065-floor)/world_axis.z)
  # Translation of the bone-parent basis has the same world axes as the hand;
  # use its original actual basis and verified relative world delta.
  data[n].append((f,o.location.copy(),delta.copy(),axis.copy()))
changes={}
for n in spares:
 o=bpy.data.objects[n];action=o.animation_data.action.copy();action.name=f'R109_{n}_Actual_Shaft_Grip';ac.play(o,action);bag=ac.channelbag(action)
 for c in list(bag.fcurves):
  if c.data_path=='location':bag.fcurves.remove(c)
 raise_m=max(0.,floor_raises[n]);values=[]
 for f,loc,delta,axis in data[n]:
  loc+=delta+axis*raise_m;values.append((f,list(loc)))
 for i in range(3):
  c=bag.fcurves.new('location',index=i);c.keyframe_points.add(len(values));c.keyframe_points.foreach_set('co',[v for f,loc in values for v in (f,loc[i])])
  for p in c.keyframe_points:p.interpolation='LINEAR'
  c.update()
 changes[n]={'target_in_original_hand':grip['palm_fit']['changes'][n]['target_in_original_hand'],'mesh_axis_point':grip['palm_fit']['changes'][n]['mesh_axis_point'],'constant_axial_floor_raise_m':raise_m,'sample_step':.125,'action':action.name,'changed_channels':['location']}
scene.frame_set(1);bpy.context.view_layer.update();out=Path(os.environ.get('BYZANTINE_ART_WORK','D:/Codex-art-work/shcde-byzantine-mod'))/'vanguard-javelin-throw-grip-r109';out.mkdir(parents=True,exist_ok=True);dest=out/'vanguard_javelin_throw_r109.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
m={'scene':str(dest),'sha256':sha(dest),'rig':rig.name,'action':source['action'],'kit':'javelin3','frames':frames,'source_fps':scene.render.fps,'preview_fps':20,'raw_render_root':str(out),'baseline_scene':source['scene'],'baseline_sha256':source['sha256'],'approved_grip_scene':grip['scene'],'approved_grip_sha256':grip['sha256'],'palm_fit':grip['palm_fit'],'changes':changes,'status':'PROPOSED grip-only throw candidate; original body/shield/right throwing assembly protected. Full saved and visual review pending; no export/install.'}
(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R109 fitted actual shafts',changes,flush=True)
