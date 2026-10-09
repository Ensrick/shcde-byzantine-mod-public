"""Create explicit AF-only saved-scene checker and renderer receipt."""
import hashlib,json,re
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=(H/'check_saved_u.py').read_text().replace('Reopen U,','Reopen AF,').replace('fresh_end_grip_u','fresh_end_grip_af').replace('saved_u_pose_checks','saved_af_pose_checks')
(H/'check_saved_af.py').write_text(s,encoding='utf-8')
scene=H/'out/fresh_end_grip_af.blend'
directions=H/'out/directions_af.json'
directions.write_text(json.dumps({'schema':'hoplite_r43_neutral_root_cameras/1','source_scene_sha256':sha(scene),
    'camera_heading_basis':'Native neutral root: hip lateral +X, facing -Y; fixed cardinal orthographic cameras',
    'camera_directions':{'front':[0,-1,0],'back':[0,1,0],'left':[1,0,0],'right':[-1,0,0]}},indent=2)+'\n')
renderer=(H/'render_static.py').read_text().replace("H / 'out/directions_u.json'","H / 'out/directions_af.json'")
renderer=re.sub(r"DIRECTION_SHA = '[0-9a-f]+'", "DIRECTION_SHA = '"+sha(directions)+"'",renderer)
(H/'render_static_af.py').write_text(renderer,encoding='utf-8')
