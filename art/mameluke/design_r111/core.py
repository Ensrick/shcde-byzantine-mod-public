"""R111 current-outfit complete melee; explicit frozen source authorities."""
from pathlib import Path
import hashlib, importlib.util, json, sys, math
import bpy, numpy as np
from mathutils import Matrix, Vector
H = Path(__file__).resolve().parent
O = Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r111')
sys.path.insert(0, str(H.parent/'design_r108'))
import adopt as old
a=old.a; LANCE=old.LANCE; CTRL=old.CTRL; CHAIN=a.CHAIN
def read(p): return json.loads((H.parent/p).read_text(encoding='utf-8'))
def write(n,x): (H/n).write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8')
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def mat(m): return np.array(m).tolist()
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
BANKS=read('design_r108/CURRENT_REVIEW.json')['native_banks']
SOURCES={}
for stroke in ['downward','upward']:
    z=read('design_r69/'+stroke+'/bake_receipt.json')
    SOURCES['saber_'+stroke]={'scene':z['scene'],'sha256':z['sha256'],'frames':round(z['period_seconds']*40),'loadout':'saber','approval':'design_r69/AUTHOR_APPROVAL_2026-10-08.json'}
for stroke in ['medium','downward']:
    z=read('design_r67/'+stroke+'/bake_receipt.json')
    SOURCES['lance_'+stroke]={'scene':z['scene'],'sha256':z['sha256'],'frames':100,'loadout':'lance','approval':'No separate Mameluke verdict located; preserved candidate for current requested review.'}
NEUTRAL=read('design_r74/AUTHOR_APPROVAL_2026-10-09.json')['approved']['saber']
def source_profile(r,p):
    setup=p['source_guard_profile']
    for key,(lo,hi) in setup['limits_deg'].items():
        b=r.pose.bones[setup['controls'][key]]
        q=b.constraints['Cataphract anatomical bounds']
        for axis,x,y in zip('xyz',lo,hi):
            setattr(q,'min_'+axis,math.radians(x));setattr(q,'max_'+axis,math.radians(y))
    r['cataphract_arm_guard_setup']=json.dumps(setup)
    a.controls.validate(r,setup)
def limits(r):
    profile=json.loads(r['cataphract_arm_guard_setup']);a.controls.validate(r,profile);count=0
    for b in r.pose.bones:
        for q in b.constraints:
            if q.type=='LIMIT_ROTATION':
                for j,axis in enumerate('xyz'):
                    if getattr(q,'use_limit_'+axis):
                        assert getattr(q,'min_'+axis)-2e-6<=b.rotation_euler[j]<=getattr(q,'max_'+axis)+2e-6,(b.name,axis,'original native bound')
                        count+=1
    assert count>=24
    return count
def activate(p):
    if 'actor' in p:a.ACTOR=p['actor']
    if 'source_guard_profile' in p:source_profile(bpy.data.objects[a.ACTOR],p)
    for n,name in p['actions'].items():
        ob=bpy.data.objects[n];ob.animation_data_create();ob.animation_data.action=bpy.data.actions[name] if name else None
        if name and len(ob.animation_data.action.slots):ob.animation_data.action_slot=ob.animation_data.action.slots[0]
    for n,b in [(a.SWORD,'hand_r' if p['loadout']=='saber' else 'pelvis'),(a.SHIELD,'lowerarm_l'),(LANCE,'hand_r')]:old.bone_mount(bpy.data.objects[n],b,p['mounts'][n])
    old.set_loadout(p['loadout'],p)
    if p.get('combat_cuff'):
        pair=p['combat_cuff'];original=bpy.data.objects[pair['original']];derived=bpy.data.objects[pair['derived']]
        for j,slot in enumerate(original.material_slots):derived.material_slots[j].link='OBJECT';derived.material_slots[j].material=slot.material
        original.hide_render=True;derived.hide_render=False
    if p.get('combat_lining'):
        pair=p['combat_lining'];original=bpy.data.objects[pair['original']];derived=bpy.data.objects[pair['derived']]
        for j,slot in enumerate(original.material_slots):derived.material_slots[j].link='OBJECT';derived.material_slots[j].material=slot.material
        original.hide_render=True;derived.hide_render=False
    for name in json.loads(bpy.context.scene.get('Mameluke_R111_underlaps','[]')):
        bpy.data.objects[name].hide_render=name!=p['underlap']
    if p.get('underlap'):bpy.data.objects['Mameluke_R56_Saddle_Rear_Coverage_Underlap'].hide_render=True
    s=bpy.context.scene;s.frame_start=1;s.frame_end=p['end'];s.render.fps=40;s.render.fps_base=1
    a.frame(1)
def cuff_scope(p):
    scope=old.cuff_scope(p['style'])
    if p.get('combat_cuff'):scope[p['combat_cuff']['derived']]=scope.pop(p['combat_cuff']['original'])
    if p.get('combat_lining'):scope[p['combat_lining']['derived']]=scope.pop(p['combat_lining']['original'])
    return scope
def metal(p):
    return p['combat_cuff']['derived'] if p.get('combat_cuff') else 'Mameluke_R88_Cataphract_R83_Full_Original_boots' if p['style']=='scale' else 'Mameluke_R102_Lamellar_Cataphract_Varangian_Bracers_Greaves_Boo'
