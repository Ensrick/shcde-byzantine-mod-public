from pathlib import Path
import json,hashlib
own=Path(__file__).resolve().parent;work=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death/source_floor_probe_v3_run1')
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
d=load(work/'RESULT.json');clock=load(work/'CLOCK_PREFLIGHT.json');r=[]
for phase in d['rows']:
    physical=[o for o in phase['objects'] if 'minimum_z' in o and o['visible_flags']['camera_ray_visible']]
    bad=sorted([o for o in physical if o['below3mm_vertex_count']],key=lambda o:o['below_actual_source_ground_mm'],reverse=True)
    r.append(dict(source_phase=phase['source_phase'],ground_z=phase['ground_z'],violations=[dict(name=o['name'],min_z=o['minimum_z'],below_ground_mm=o['below_actual_source_ground_mm'],vertices=o['below3mm_vertex_count']) for o in bad],empty_preservation_only=[o['name'] for o in phase['objects'] if 'minimum_z' not in o]))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
result=dict(status='Complete actual source-floor/clock result; uncorrected source outfit is not floor-safe',source_sha256=d['source_sha256'],actual_source_clock=dict(scene_range=d['scene_range'],fps=d['fps'],fps_base=d['fps_base'],active_body=d['active_body_action'],active_weapon=d['active_mace_action']),source_current_raw_mace_match=d['current_raw_mace_geometry_match'],phase_summary=r,clock=clock,result_sha256=sha(work/'RESULT.json'),clock_sha256=sha(work/'CLOCK_PREFLIGHT.json'),native_exit=load(work.with_suffix('.json'))['exit_code'])
(work/'SUMMARY.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
