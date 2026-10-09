import hashlib,json,re
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=(H/'check_saved_u.py').read_text().replace('Reopen U,','Reopen AJ,').replace('fresh_end_grip_u','fresh_end_grip_aj').replace('saved_u_pose_checks','saved_aj_pose_checks')
(H/'check_saved_aj.py').write_text(s,encoding='utf-8')
scene=H/'out/fresh_end_grip_aj.blend';directions=H/'out/directions_aj.json'
directions.write_text(json.dumps({'schema':'hoplite_r43_neutral_root_cameras/1','source_scene_sha256':sha(scene),
    'camera_heading_basis':'Native neutral root: hip lateral +X, facing -Y; fixed cardinal orthographic cameras',
    'camera_directions':{'front':[0,-1,0],'back':[0,1,0],'left':[1,0,0],'right':[-1,0,0]}},indent=2)+'\n')
renderer=(H/'render_static.py').read_text().replace("H / 'out/directions_u.json'","H / 'out/directions_aj.json'")
renderer=re.sub(r"DIRECTION_SHA = '[0-9a-f]+'", "DIRECTION_SHA = '"+sha(directions)+"'",renderer)
(H/'render_static_aj.py').write_text(renderer,encoding='utf-8')
# Materialize the complete new builder, with no nested generated-script chain.
setup=(H/'build_static_u_native.py').read_text().split('report={')[0]
tail=(H/'build_grasp_refit_aj.py').read_text().split("exec(compile(setup,str(H/'build_static_u_native.py'),'exec'),globals())\n",1)[1]
setup=setup.replace("sourceG={s:oldT.inverted()@W@pb['hand_'+s].matrix for s in 'lr'}\n",'')
setup=setup.split('# Closed source fists define')[0]
(H/'build_pose.py').write_text(setup+'\n# Reference-led native arm and new contact fitting, R43 AJ.\n'+tail,encoding='utf-8')
print('AJ checker, canonical standalone builder and camera pins saved.')
