"""Measure source-aligned transfer alternatives before rebuilding full candidates."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shield_pennant_r18'))
import bpy
import common
import fit
from mathutils import Vector

scene_path,build_path,out=map(Path,sys.argv[sys.argv.index('--')+1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(scene_path))
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False
    obj.hide_set(False)
bank=json.loads(scene['r12_bank'])
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
boards={s:fit.evaluated(bpy.data.objects['R21 transfer | '+n]) for s,n in bank['shields'].items()}
surfaces=[]
for f in [13.5,20.5,*[30+i*.5 for i in range(10)]]:
    scene.frame_set(int(f),subframe=f%1)
    surfaces.append((f,*fit.evaluated(body)))
scans=[]
for dx,dy,dz in ((-.04,0,0),(-.08,0,0),(-.12,0,0),(-.04,.04,0),(-.08,.04,0),(-.04,0,.08),(-.08,0,.08),(-.12,0,.08)):
    row=dict(inward_m=-dx,forward_m=dy,up_m=dz,shields={})
    for shape,(points,faces) in boards.items():
        moved=[p+Vector((dx,-dy,dz)) for p in points]
        row['shields'][shape]=[len(fit.crossings(moved,faces,p,f)) for frame,p,f in surfaces]
    scans.append(row)
scene.frame_set(113)
rig=bpy.data.objects['Templar']
shoulder=fit.position(rig,rig.pose.bones['mixamorig:RightArm'])
hand=fit.world(rig,rig.pose.bones['mixamorig:RightHand'])
hand_axis=(fit.position(rig,rig.pose.bones['mixamorig:RightHand'],True)-hand.translation).normalized()
build=json.loads(build_path.read_text())
low,axis=[Vector(build['lance_stow'][n]) for n in ('butt_world','axis')]
local=Vector(build['lance_stow']['palm_socket_local'])
length=(fit.position(rig,rig.pose.bones['mixamorig:RightForeArm'],True)-fit.position(rig,rig.pose.bones['mixamorig:RightForeArm'])).length
lance=[]
for cm in range(165,226,5):
    wrist=low+axis*(cm/100)-hand.to_quaternion()@(local*.4)
    elbow=wrist-hand_axis*length
    lance.append(dict(pickup_distance_m=cm/100,wrist=list(wrist),desired_elbow=list(elbow),upper_required_length_m=(elbow-shoulder).length))
result=dict(shield_scan=scans,lance_scan=lance,shoulder=list(shoulder),hand_axis=list(hand_axis),
    actual_upper_m=(fit.position(rig,rig.pose.bones['mixamorig:RightArm'],True)-shoulder).length)
out.write_text(json.dumps(result,indent=2))
print(json.dumps(result))
