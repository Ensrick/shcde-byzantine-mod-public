"""Reopened semantic keys, original fingers and actual equipped blade pace."""
import bpy,importlib.util,json,math,sys,bisect
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1];REPO=HERE.parents[3]
ROOT=Path('D:/CodexArtReviews/sentinel_axe_acceleration_r71')
sys.path.insert(0,str(REPO/'art/reference_workflow/checks'))
from retime_math import map_frame
sp=importlib.util.spec_from_file_location('retime_operator',REPO/'art/reference_workflow/checks/retime_action.py')
m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
read=lambda p:json.loads(p.read_text())
knots=read(HERE/'knots.json');rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
source=bpy.data.actions['Sentinel_Axe_Sweep_R53'];candidate=bpy.data.actions['Sentinel_Accelerating_Horizontal_R71']
report=read(ROOT/'retime.json');curves={(c.data_path,c.array_index):c for c in m.all_curves(candidate)}
semantic_error=0
for c in m.all_curves(source):
    times=[p.co.x for p in curves[(c.data_path,c.array_index)].keyframe_points]
    assert len(times)==report['baked_key_times'],'Blender discarded a baked key'
    for p in c.keyframe_points:
        target=map_frame(float(p.co.x),knots);i=bisect.bisect_left(times,target)
        error=min(abs(t-target) for t in times[max(0,i-1):i+1])
        semantic_error=max(semantic_error,error);assert error<1e-5,'Original semantic key missing after reopen'
print('All original semantic keys retained after reopen',flush=True)
original={n:Matrix(mat) for n,mat in read(UNIT/'review/alert_elbow_open_r39/alert_base.json')['basis'].items() if n.startswith(('index_','middle_','pinky_','ring_','thumb_'))}
assert len(original)==40
head=Vector(read(ROOT/'source_trajectory.json')['blade_local']);mount=Matrix(read(UNIT/'review/axe_sweep_r53/fitted.json')['axe_mount'])
def assign(action):
    rig.animation_data.action=action
    if action.slots:rig.animation_data.action_slot=action.slots[0]
def evaluate(frame):
    bpy.context.scene.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update()
assign(candidate);finger_error=0
for i in range(64):
    evaluate(1+48*i/63)
    finger_error=max(finger_error,max(abs(rig.pose.bones[n].matrix_basis[a][b]-mat[a][b]) for n,mat in original.items() for a in range(4) for b in range(4)))
assert finger_error<2e-5
print('All 40 original finger controls preserved',flush=True)
results=[]
for action,label in ((source,'baseline'),(candidate,'candidate')):
    assign(action);lo,hi=action.frame_range;duration=(hi-lo)/30;times=np.linspace(lo,hi,529)
    points=[]
    for t in times:evaluate(float(t));points.append(tuple(rig.pose.bones['hand_r'].matrix@mount@head))
    speeds=np.linalg.norm(np.diff(np.array(points),axis=0),axis=1)/(duration/528)
    source_times=np.array([map_frame(float(t),knots,inverse=True) if label=='candidate' else t for t in times])
    intervals=[]
    for a,b in ((19,22),(22,25),(25,28),(28,31)):
        selected=(source_times[:-1]>=a)&(source_times[:-1]<b)
        intervals.append(float(speeds[selected].mean()))
    settle=(map_frame(43,knots)-map_frame(31,knots))/30 if label=='candidate' else .4
    checks={'overhead_duration_match':abs(duration-1.6)<1e-7,'accelerating_delivery':all(b>a*1.15 for a,b in zip(intervals,intervals[1:])),'settle_not_long':settle<.2}
    results.append({'label':label,'duration_s':duration,'cut_interval_mean_blade_speeds_m_s':intervals,'peak_blade_speed_m_s':float(speeds.max()),'settle_duration_s':settle,'checks':checks,'passed':all(checks.values())})
    print('Measured',label,flush=True)
assert not results[0]['passed'] and results[1]['passed'],results
out={'baseline_red_candidate_green':True,'results':results,'all_650_channels_reopened':len(curves)==650,'semantic_key_time_max_error_frames':semantic_error,'original_finger_controls':40,'original_finger_max_matrix_error':finger_error,'coverage':'Actual saved rig and fitted blade centroid; sampled timing/pose preservation, not physical impact or continuous anatomical certification.'}
(ROOT/'timing_audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
