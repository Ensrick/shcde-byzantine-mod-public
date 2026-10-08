"""Measure the actual equipped cape at body recovery, not a preview tail."""
import bpy,hashlib,json,math,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from clock import map_frame

HERE=Path(__file__).resolve().parent
BASE=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r6/icon_bearer_varangian_cut_r6_LOCAL.blend')
OUT=next((Path(x.split('=',1)[1]) for x in sys.argv if x.startswith('--folder=')),Path('D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r7'))
CAND=OUT/(OUT.name+'_LOCAL.blend')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def positions(name,f):
    sc=bpy.context.scene;sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    obj=bpy.data.objects[name];ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
    co=np.array([ev.matrix_world @ v.co for v in mesh.vertices],dtype=float);ev.to_mesh_clear()
    assert len(co)>0 and np.isfinite(co).all()
    return co
def measure(path,first,recovered,last,factor,clock=None):
    rep=json.loads((path.parent/'receipt.json').read_text())
    assert sha(path)==rep['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    names={c['object'] for c in rep['native_cloths']}
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type=='CLOTH':m.show_viewport=m.show_render=o.name in names
        if o.type=='MESH' and not o.hide_render:o.hide_viewport=False;o.hide_set(False)
    cape=rep['native_cloths'][0]['object']
    start=positions(cape,first);rows=[]
    for label,t in [('body_recovered',recovered),('full_source_end',last)]:
        end=positions(cape,t);diff=np.linalg.norm(end-start,axis=1)
        # Runtime-time velocity over the final one rendered frame, preserving
        # the simulation's time map. Do not report source speed as game speed.
        source_t=(clock['active_source_end'] if label=='body_recovered' else clock['source_last']) if clock else None
        previous_frame=map_frame(source_t-1,clock) if clock else t-factor
        prev=positions(cape,previous_frame);v=(end-prev)*30
        rows.append({'boundary':label,'native_frame':t,'previous_native_frame':previous_frame,'runtime_seconds':(source_t-clock['source_first'])/30 if clock else (t-first)/factor/30,
            'cape_rms_difference_mm':float(np.sqrt(np.mean(diff**2))*1000),
            'cape_max_difference_mm':float(diff.max()*1000),
            'cape_runtime_velocity_rms_mm_s':float(np.sqrt(np.mean(np.sum(v*v,axis=1)))*1000),
            'cape_runtime_velocity_max_mm_s':float(np.linalg.norm(v,axis=1).max()*1000)})
    active=rows[0]
    # Local conservative review guard, not a universally valid cloak threshold.
    passed=active['cape_rms_difference_mm']<=25 and active['cape_max_difference_mm']<=100 and active['cape_runtime_velocity_rms_mm_s']<=100
    return {'scene_sha256':sha(path),'cape_object':cape,'actual_vertices':len(start),'first':first,'active_end':recovered,'full_source_end':last,'playback_factor':factor,'clock':clock,'thresholds':{'rms_difference_mm':25,'max_difference_mm':100,'runtime_velocity_rms_mm_s':100},'rows':rows,'settled_at_actual_body_recovery':passed}
assert sha(BASE)=='53f4c403ce2132994870515b8b3a88d2834b3b54abc39d72de5fef5e08b15780'
result={'author_report':"The cloak doesn't return to rest before the animation completes",'baseline':measure(BASE,85,121.66666666666666,130,1),
    'limits':['Actual evaluated cape triangle vertices at same recovered body pose; does not certify continuous garment clearance or every join.','Local review thresholds are numeric guards; visual author review is still required.','Steady wind may leave a small natural residual; no force-return/blend/filter is applied.']}
assert not result['baseline']['settled_at_actual_body_recovery'],'Reproduce the rejected boundary first'
if '--baseline-only' not in sys.argv:
    body=json.loads((OUT/'body_receipt.json').read_text());t=body['retiming'];first=t['first'];factor=t['factor']
    recovered=t.get('active_end',first+factor*(61.666666666666664-25))
    result['candidate']=measure(CAND,first,recovered,t['last'],factor,t if 'knots' in t else None)
    result['candidate_sha256']=sha(CAND)
target='baseline_settle.json' if '--baseline-only' in sys.argv else 'settle_audit.json'
(HERE/target).write_text(json.dumps(result,indent=2)+'\n');(OUT/target).write_text(json.dumps(result,indent=2)+'\n')
print('## actual cape boundary',json.dumps(result),flush=True)
if '--require' in sys.argv:assert result['candidate']['settled_at_actual_body_recovery'],'Cape does not yet settle by active recovery; do not append a standing tail'
