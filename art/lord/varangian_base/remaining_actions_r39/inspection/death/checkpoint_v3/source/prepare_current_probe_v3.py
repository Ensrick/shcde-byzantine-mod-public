"""Apply observer empty-geometry lesson to the unrun current diagnostic too."""
from pathlib import Path
import ast,json,hashlib
own=Path(__file__).resolve().parent
s=(own/'probe_current_floor_v2.py').read_text(encoding='utf-8')
s=s.replace("worst={};final={};peaks={};rows=[];body_equivalence_max=0", "typed=load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json');expected={o['name']:o for o in typed['objects']}\ndef checkpoint(name,row):\n    with (OUT/name).open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\\n');f.flush()\nworst={};final={};peaks={};rows=[];body_equivalence_max=0;empty_current=[]")
s=s.replace("        ground,_=gk.world_mesh(bpy.data.objects['Ground']);floor=float(ground[:,2].min());assert np.ptp(ground[:,2])<1e-5", "        ground,tr_ground=gk.world_mesh(bpy.data.objects['Ground']);assert len(ground)>=3 and len(tr_ground)>0,'Required current Ground empty';floor=float(ground[:,2].min());assert np.ptp(ground[:,2])<1e-5")
s=s.replace("            v,tr=gk.world_mesh(ob);index=int(np.argmin(v[:,2]));depth=max(0,floor-float(v[index,2]));below=np.flatnonzero(v[:,2]<floor-.003)", "            info=dict(native_frame=float(frame),source_phase=float(frame/2),name=ob.name,raw_vertices=len(ob.data.vertices),raw_polygons=len(ob.data.polygons),visible_flags=dict(hide_render=ob.hide_render,hide_viewport=ob.hide_viewport,hidden=ob.hide_get(),camera_ray_visible=getattr(ob,'visible_camera',True)),typed_source_role=expected.get(ob.name,{}).get('role','not_in_typed_source'))\n            checkpoint('OBJECT_ENTER.jsonl',info)\n            v,tr=gk.world_mesh(ob);info.update(evaluated_vertices=len(v),evaluated_triangles=len(tr));checkpoint('OBJECT_COUNTS.jsonl',info)\n            if not len(v) or not len(tr):\n                info['status']='EMPTY_CURRENT_EVALUATED_SURFACE; no physical pass'\n                info['source_capture_was_nonempty']=bool(expected.get(ob.name,{}).get('world_vertices',0))\n                empty_current.append(info);objects.append(info);checkpoint('EMPTY_CURRENT.jsonl',info)\n                assert ob.name!='Lord_Mace','Required current mace unexpectedly empty'\n                continue\n            index=int(np.argmin(v[:,2]));depth=max(0,floor-float(v[index,2]));below=np.flatnonzero(v[:,2]<floor-.003)")
s=s.replace("max(r['below_ground_mm'] for r in objects)","max(r.get('below_ground_mm',0) for r in objects)")
s=s.replace("phase_count=len(rows),worst_per_object=worst", "phase_count=len(rows),empty_current_surface_records=empty_current,empty_geometry_not_a_pass=True,worst_per_object=worst")
p=own/'probe_current_floor_v3.py';ast.parse(s);p.write_text(s,encoding='utf-8')
run=(own/'dispatch_current_floor_probe_v2.py').read_text(encoding='utf-8').replace('CURRENT_FLOOR_PROBE_V2_FREEZE.json','CURRENT_FLOOR_PROBE_V3_FREEZE.json').replace('probe_current_floor_v2.py','probe_current_floor_v3.py')
runner=own/'dispatch_current_floor_probe_v3.py';ast.parse(run);runner.write_text(run,encoding='utf-8')
old=json.loads((own/'CURRENT_FLOOR_PROBE_V2_FREEZE.json').read_text(encoding='utf-8'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
deps={k:v for k,v in old['dependencies'].items() if not k.endswith('probe_current_floor_v2.py') and not k.endswith('dispatch_current_floor_probe_v2.py')}
for path in (p,runner,Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json')):deps[str(path)]=sha(path)
old.update(status='Prepared V3 current observer; knownSource empty failure hardened before new native grant',dependencies=deps,quality='Object telemetry/counts flush before reductions; emptycurrent geometry recorded explicitly with source nonempty expectation. Full649 diagnostic is not accepted when physical parts disappear; Ground/mace still required.')
f=own/'CURRENT_FLOOR_PROBE_V3_FREEZE.json';f.write_text(json.dumps(old,indent=2)+'\n',encoding='utf-8')
print('CURRENT_PROBE_V3_READY',sha(f),sha(p))
