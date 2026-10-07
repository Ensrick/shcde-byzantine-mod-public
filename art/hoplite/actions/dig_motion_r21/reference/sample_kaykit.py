"""Read-only KayKit motion measurements; no scene save or source mutation."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
SRC = ROOT / 'art/reference_workflow/sources/kaykit_tools_1_1'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC / 'Rig_Medium_Tools.glb'))
rig = bpy.data.objects['Rig_Medium']
for tr in rig.animation_data.nla_tracks: tr.mute = True
sc = bpy.context.scene
rig.animation_data.action = bpy.data.actions['Digging']
sc.frame_set(0); bpy.context.view_layer.update()
slot = rig.matrix_world @ rig.pose.bones['handslot.r'].head
hand = rig.matrix_world @ rig.pose.bones['hand.r'].head
axis = (hand-slot).normalized()
initial = Matrix.Translation(slot) @ Vector((0,0,1)).rotation_difference(axis).to_matrix().to_4x4() @ Matrix.Diagonal((.65,.65,.65,1))
offset = (rig.matrix_world @ rig.pose.bones['handslot.r'].matrix).inverted() @ initial

def p(n): return rig.matrix_world @ rig.pose.bones[n].head
def angle(a,b): return math.degrees(a.angle(b))
records = {}
for name, count in [('Digging',42),('Dig',140)]:
    rig.animation_data.action = bpy.data.actions[name]
    row = []
    for i in range(count+1):
        t = i/30
        ff = t*24
        sc.frame_set(math.floor(ff), subframe=ff-math.floor(ff))
        bpy.context.view_layer.update()
        tool = rig.matrix_world @ rig.pose.bones['handslot.r'].matrix @ offset
        tip = tool @ Vector((0,0,-.93))
        axis = (tool.to_3x3() @ Vector((0,0,1))).normalized()
        torso = p('chest')-p('hips')
        r = {'t':t, 'blade_tip':list(tip), 'shaft_top':list(tool@Vector((0,0,.65))),
             'shaft_pitch_deg':math.degrees(math.asin(abs(axis.z))),
             'torso_forward_lean_deg':math.degrees(math.atan2(-torso.y,torso.z)),
             'points':{n:list(p(n)) for n in ['hips','chest','head','upperarm.l','lowerarm.l','wrist.l','hand.l','handslot.l','upperarm.r','lowerarm.r','wrist.r','hand.r','handslot.r','foot.l','foot.r']}}
        for side in ['l','r']:
            shoulder,elbow,wrist = [p(f'{n}.{side}') for n in ['upperarm','lowerarm','wrist']]
            r[f'elbow_flex_{side}_deg'] = 180-angle(shoulder-elbow,wrist-elbow)
        row.append(r)
    records[name] = row
out = {'provenance':'Original KayKit tools GLB; fixed inferred shovel offset derived from Digging start using existing 0.65-scale fixture; positions in Blender world metres. No glove or collision certification.', 'sample_hz':30, 'records':records}
(HERE/'kaykit_dense_motion.json').write_text(json.dumps(out,indent=2))
for name,row in records.items():
    print(name)
    for key in ['shaft_pitch_deg','torso_forward_lean_deg','elbow_flex_l_deg','elbow_flex_r_deg']:
        lo,hi = min(row,key=lambda x:x[key]),max(row,key=lambda x:x[key])
        print(key,round(lo[key],3),'at',round(lo['t'],3),'to',round(hi[key],3),'at',round(hi['t'],3))
    for axis in range(3):
        lo,hi = min(row,key=lambda x:x['blade_tip'][axis]),max(row,key=lambda x:x['blade_tip'][axis])
        print('blade_'+('x','y','z')[axis],round(lo['blade_tip'][axis],4),'at',round(lo['t'],3),'to',round(hi['blade_tip'][axis],4),'at',round(hi['t'],3))
