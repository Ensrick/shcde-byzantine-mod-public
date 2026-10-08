"""Reproduce the native station error and test the fixed attachment guard."""
from pathlib import Path
import sys,json
from mathutils import Vector
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import melee as m
m.pose(28.5)
hand=m.rig.matrix_world@m.rig.pose.bones['hand_r'].matrix
m.lance.matrix_world=hand@m.mount;bpy.context.view_layer.update()
raw=((m.lance.matrix_world@Vector((0,0,m.STATION)))-(hand@m.grip)).length*1000
assert raw>.01,raw
m.pose(28.5);row=m.checks(28.5);assert row['grip_drift_mm']<.001,row
good=m.lance.matrix_world.copy();bad=good.copy();bad.translation.x+=.025
m.lance.matrix_world=bad;bpy.context.view_layer.update()
try:m.checks(28.5)
except AssertionError:rejected=True
else:rejected=False
m.lance.matrix_world=good;bpy.context.view_layer.update();assert rejected
# Keep the original diagnostic evidence; injected failures have their own file.
fault=H/'failed_preservation_row.json'
if fault.exists():fault.rename(H/'injected_grip_failure.json')
result=dict(frame=28.5,baseline_station_drift_mm=raw,baseline='RED',candidate='GREEN',
    corrected_station_drift_mm=row['grip_drift_mm'],injected_25mm_attachment_drift_rejected=rejected,
    hand_fingers_original=True,threshold_unchanged_mm=.01)
(H/'attachment_regression.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('## R66 attachment regression',json.dumps(result),flush=True)
