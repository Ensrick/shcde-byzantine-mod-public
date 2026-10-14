"""R109: complete approved walking motion on the current fitted outfits."""
from pathlib import Path
import sys,json,importlib.util,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r109')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
sys.path.insert(0,str(H.parent/'design_r108'))
import adopt as old
a=old.a
LANCE=old.LANCE
CTRL=old.CTRL
CHAIN=a.CHAIN
def read(f):return json.loads((H.parent/f).read_text(encoding='utf-8'))
def write(name,x):(H/name).write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mat(m):return np.array(m).tolist()
SOURCES={
 'walk':read('design_r98/walk_scene_receipt.json'),
 'lance':read('design_r82/AUTHOR_APPROVAL_2026-10-10.json'),
 'relaxed':read('design_r104/scene_receipt.json')}
BANKS=read('design_r108/CURRENT_REVIEW.json')['native_banks']
def opened(z):
    assert sha(z['scene'])==z['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=z['scene']);a.frame(1)
def activate(p):
    for n,name in p['actions'].items():
        ob=bpy.data.objects[n];ob.animation_data_create();ob.animation_data.action=bpy.data.actions[name] if name else None
        if name and len(ob.animation_data.action.slots):ob.animation_data.action_slot=ob.animation_data.action.slots[0]
    for n,b in [(a.SWORD,'hand_r' if p['loadout']=='saber' else 'pelvis'),(a.SHIELD,'lowerarm_l'),(LANCE,'hand_r')]:old.bone_mount(bpy.data.objects[n],b,p['mounts'][n])
    old.set_loadout(p['loadout'],p)
    bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=33;bpy.context.scene.render.fps=40;bpy.context.scene.render.fps_base=1;a.frame(1)
def limits(r):
    profile=json.loads(r['cataphract_arm_guard_setup']);a.controls.validate(r,profile);count=0
    for b in r.pose.bones:
        for q in b.constraints:
            if q.type=='LIMIT_ROTATION':
                for j,axis in enumerate('xyz'):
                    if getattr(q,'use_limit_'+axis):
                        assert getattr(q,'min_'+axis)-2e-6<=b.rotation_euler[j]<=getattr(q,'max_'+axis)+2e-6,(b.name,axis,'native bound');count+=1
    assert count>=24;return count
