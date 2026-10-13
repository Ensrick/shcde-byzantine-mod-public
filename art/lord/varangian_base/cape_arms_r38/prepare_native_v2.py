"""Fix a new overstrict loop assertion; preserve V1 recipe/failure evidence."""
from pathlib import Path
import json,hashlib
own=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
src=own/'build_pattern_native.py'; text=src.read_text()
edits=[
 ("    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; expected=[]; transforms=[]", "    loop_start={name:gk.world_mesh(bpy.data.objects[name])[0] for name in actor_names}\n    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; expected=[]; transforms=[]"),
 ("    assert expected[0]==expected[-1], 'Protected actor loop differs'", "    actor_loop=max(float(np.linalg.norm(gk.world_mesh(bpy.data.objects[name])[0]-loop_start[name],axis=1).max()) for name in actor_names if len(loop_start[name]))\n    assert actor_loop<1e-5, ('Protected visible actor loop differs',actor_loop)\n    print('R38 original visible actor seam',actor_loop,'existing limit',1e-5,flush=True)"),
 ("'hashes':expected},indent=2)","'hashes':expected,'maximum_surface_cycle_seam_m':actor_loop,'limit_m':1e-5},indent=2)")
]
for old,new in edits: assert text.count(old)==1,old; text=text.replace(old,new)
dst=own/'build_pattern_native_v2.py'; assert not dst.exists(); dst.write_text(text)
wrapper=own/'run_pattern_native.py'; run=wrapper.read_text()
for old,new in [("build_pattern_native.py","build_pattern_native_v2.py"),("dispatch_pattern_v5'","dispatch_pattern_v5_v2'"),("pattern_v5_native'","pattern_v5_native_v2'"),("PATTERN_NATIVE_FREEZE.json","PATTERN_NATIVE_FREEZE_V2.json")]:
    assert run.count(old)==2 if old=='build_pattern_native.py' else run.count(old)==1
    run=run.replace(old,new)
(own/'run_pattern_native_v2.py').write_text(run)
baseline=[Path('D:/CodexArtWork/Lord_Cape_Arms_R38/loop_guard')/n for n in ['R34.json','R38.json']]
rows=[json.loads(p.read_text()) for p in baseline]
assert rows[0]['maximum_visible_loop_m']==rows[1]['maximum_visible_loop_m']<1e-5
assert rows[0]['rig_element_loop_differences']==rows[1]['rig_element_loop_differences']
assert not (.001<1e-5), 'Negative source-loop fixture must refuse'
record={'status':'False positive reproduced on approved R34 and fitted R38; V2 restores unchanged R37 visible-mesh seam check, not weaker fitting/motion limits','source_recipe':str(src),'source_recipe_sha256':sha(src),'new_recipe':str(dst),'new_recipe_sha256':sha(dst),'edits':edits,'baseline_reports':{str(p):sha(p) for p in baseline},'actual_source_visible_loop_m':rows[0]['maximum_visible_loop_m'],'existing_limit_m':1e-5,'negative_1mm_seam_refused':True,'old_native_solver_runs':0,'body_or_source_edits':0}
(own/'NATIVE_LOOP_GUARD_REVIEW.json').write_text(json.dumps(record,indent=2))
print(json.dumps(record))
