"""Preserve R46; prepare separately owned R47 review helpers."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;S=H.parent/'dig_body_stroke_r46';ROOT=H.parents[3]
for n in ('native.py','body.py','render_motion.py','check_saved.py','check_preservation.py','assemble_media.py','export_body.py','check_video.py','cleanup.py','commit_review.py','inspect_tracking.py','summarize_geometry.py'):
 s=(S/n).read_text(encoding='utf-8').replace('r46','r47').replace('R46','R47')
 if n=='export_body.py':s=s.replace("'duration':4.8", "'duration':3.2").replace("'Dig_T_Grip_Empty_Shove_Lever_Lift_Recover'","'Dig_T_Grip_Loaded_Shove_Lift_Dump_Recover'")
 if n=='check_video.py':s=s.replace('==72','==48').replace('(1,25,49,72)','(1,15,29,48)').replace("'frames':72","'frames':48").replace("'duration_s':4.8","'duration_s':3.2")
 if n=='assemble_media.py':s=s.replace('(1,49,97,145,193,241,289)','(1,33,65,97,129,161,193)').replace('replace(\'loaded lift\',\'empty lift\')',"replace('loaded lift','loaded lift')").replace('actual4.8s','actual3.2s').replace('exact4.8s','exact3.2s')
 if n=='summarize_geometry.py':s=s.replace("('r45',H.parent/'dig_tgrip_amplitude_r45/out/saved_motion_checks.json'),('r47',H/'out/saved_motion_checks.json')", "('r46',H.parent/'dig_body_stroke_r46/out/saved_motion_checks.json'),('r47',H/'out/saved_motion_checks.json')")
 if n=='check_saved.py':s=s.replace('145<=frame<=193','97<=frame<=119').replace('577 full/half','385 full/half')
 if n=='commit_review.py':s=s.replace('Correct Hoplite shovel scoop and animate stronger knees, hinge and arms','Smooth and speed approved Hoplite digging with carried dirt and side dump')
 (H/n).write_text(s,encoding='utf-8')
for n in ('level_start.json','directions_aj.json'):(H/'out'/n).write_bytes((S/'out'/n).read_bytes())
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
approval={'date':'2026-10-09','on':'R46 complete empty shovel motion','quote':'Nice! I think we finally have a suitable digging animation. I need it to be smoother and faster, with him dumping some dirt','accepted':'R46 digging motion/body/grip suitability','remaining_requested':'Smoother faster loaded dig with visible dirt dump; costume and game integration remain separately open.','source_commit':'9674419d7aaa57cddcf18a4d11ceae665bd03149','scene':pin(S/'out/hoplite_tgrip_motion.blend'),'preview':pin(S/'out/motion_4view.gif')}
(H/'R46_AUTHOR_APPROVAL.json').write_text(json.dumps(approval,indent=2)+'\n',encoding='utf-8')
