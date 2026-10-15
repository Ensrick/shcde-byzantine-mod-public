"""Current outfits and explicit approved gallop authorities, never guessed clocks."""
from pathlib import Path
import sys,json,hashlib,importlib.util
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r110')
sys.path.insert(0,str(H.parent/'design_r108'));import adopt as old
a=old.a;LANCE=old.LANCE;CTRL=old.CTRL;CHAIN=a.CHAIN
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def read(f):return json.loads((H.parent/f).read_text(encoding='utf-8'))
def write(n,x):(H/n).write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mat(m):return np.array(m).tolist()
SOURCES={'saber':read('design_r84/AUTHOR_APPROVAL_2026-10-10.json'),'lance':read('design_r76/AUTHOR_APPROVAL_2026-10-09.json')}
BANKS=read('design_r109/CURRENT_REVIEW.json')['native_banks']
ASSEMBLY=Path('D:/CodexArt/shcde-mameluke-design/design_r56/assembly.json')
def activate(p):
    import lamellar_cuff
    for n,name in p['actions'].items():
        ob=bpy.data.objects[n];ob.animation_data_create();ob.animation_data.action=bpy.data.actions[name] if name else None
        if name and len(ob.animation_data.action.slots):ob.animation_data.action_slot=ob.animation_data.action.slots[0]
    for n,b in [(a.SWORD,'hand_r' if p['loadout']=='saber' else 'pelvis'),(a.SHIELD,'lowerarm_l'),(LANCE,'hand_r')]:old.bone_mount(bpy.data.objects[n],b,p['mounts'][n])
    old.set_loadout(p['loadout'],p);lamellar_cuff.visibility(p);s=bpy.context.scene;s.frame_start=1;s.frame_end=33;s.render.fps=40;s.render.fps_base=1;a.frame(1)
def limits(r):
    profile=json.loads(r['cataphract_arm_guard_setup']);a.controls.validate(r,profile);count=0
    for b in r.pose.bones:
        for q in b.constraints:
            if q.type=='LIMIT_ROTATION':
                for j,axis in enumerate('xyz'):
                    if getattr(q,'use_limit_'+axis):assert getattr(q,'min_'+axis)-2e-6<=b.rotation_euler[j]<=getattr(q,'max_'+axis)+2e-6,(b.name,axis);count+=1
    assert count>=24;return count
