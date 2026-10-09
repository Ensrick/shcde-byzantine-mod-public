"""Read-only inventory and actual complete donor motion; no builder imports."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
O=Path('D:/CodexArt/shcde-mameluke-design/design_r70');O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt=R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json'
approval=receipt.parent/'author_approval.json'
d=json.loads(receipt.read_text());a=json.loads(approval.read_text())
source=Path(d['scene']);assert sha(source)==d['scene_sha256']==a['scene_sha256']
recipient=H.parent/'design_r69/upward/bake_receipt.json'
b=json.loads(recipient.read_text());dest=Path(b['scene']);assert sha(dest)==b['sha256']
def frame(f):
    bpy.context.scene.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update()
def inventory(p):
    bpy.ops.wm.open_mainfile(filepath=str(p));frame(1)
    scene=bpy.context.scene
    out={'path':str(p),'sha256':sha(p),'frames':[scene.frame_start,scene.frame_end],'fps':scene.render.fps,'rigs':{},'objects':[]}
    for o in scene.objects:
        if o.type=='ARMATURE':
            out['rigs'][o.name]={'world':list(map(list,o.matrix_world)),'parent':o.parent.name if o.parent else None,
              'properties':{k:str(o[k]) for k in o.keys() if 'guard' in k or 'setup' in k},
              'bones':{b.name:{'parent':b.parent.name if b.parent else None,'rest':list(map(list,b.bone.matrix_local)),
                'basis':list(map(list,b.matrix_basis)),'posed':list(map(list,b.matrix)), 'rotation_mode':b.rotation_mode,
                'constraints':[(c.name,c.type,c.influence,c.mute) for c in b.constraints]} for b in o.pose.bones}}
        elif not o.hide_render:
            out['objects'].append({'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,
              'parent_bone':o.parent_bone,'world':list(map(list,o.matrix_world)),'vertices':len(o.data.vertices) if o.type=='MESH' else None,
              'modifiers':[(m.name,m.type,m.show_viewport,m.show_render,getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers],
              'constraints':[(c.name,c.type,c.influence) for c in o.constraints],
              'shapekeys':len(o.data.shape_keys.key_blocks) if o.type=='MESH' and o.data.shape_keys else 0})
    return out
donor=inventory(source)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
rig_name=rig.name
names=[b.name for b in rig.pose.bones];hnames=[b.name for b in horse.pose.bones]
objects=[rig,horse,horse.parent,bpy.data.objects['Cataphract_Shield'],bpy.data.objects['Cataphract_Lance']]
before=np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])
# Inventory only: unused appearance modifiers cost minutes per sample in this
# multi-shield master. They do not drive this rig; retain original source and
# record the disabled view state, never save it. Confirm initial poses exact.
disabled=[]
for ob in bpy.context.scene.objects:
    if ob.type=='MESH':
        for m in ob.modifiers:
            if m.show_viewport:
                disabled.append([ob.name,m.name]);m.show_viewport=False
bpy.context.view_layer.update()
assert np.max(np.abs(before-np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])))<1e-6
arrays={o.name:[] for o in objects};rb=[];hb=[]
for f in np.arange(1,193.5,.5):
    frame(f);rb.append(np.array([rig.pose.bones[n].matrix_basis for n in names]));hb.append(np.array([horse.pose.bones[n].matrix_basis for n in hnames]))
    for o in objects:arrays[o.name].append(np.array(o.matrix_world))
    if f%24==1:print('## captured donor transforms',f,flush=True)
np.savez_compressed(O/'donor_motion.npz',rider_basis=rb,horse_basis=hb,**arrays)
target=inventory(dest)
same=[];different=[]
for n,v in donor['rigs'][rig_name]['bones'].items():
    if n in target['rigs'][rig_name]['bones']:
        err=float(np.max(np.abs(np.array(v['rest'])-np.array(target['rigs'][rig_name]['bones'][n]['rest']))))
        (same if err<1e-6 else different).append({'bone':n,'rest_error':err})
out={'donor':donor,'recipient':target,'source_receipt':str(receipt),'source_receipt_sha256':sha(receipt),
     'source_approval':a,'source_approval_path':str(approval),'source_approval_sha256':sha(approval),
     'donor_rider_names':names,'donor_horse_names':hnames,'shared_equal_rest':same,'different_rest':different,
     'donor_samples':str(O/'donor_motion.npz'),'donor_samples_sha256':sha(O/'donor_motion.npz'),
     'inventory_only_disabled_modifiers':disabled,'initial_rig_pose_unchanged':True,
     'scope':'Ordinary native Mameluke fall adaptation only; no sprite/runtime/install/game/desktop. Original source assets untouched.',
     'motion_provenance':'Quaternius CC0 horse Death plus existing locally physics-adapted rider fall; not human mounted mocap.',
     'installed':False,'author_review':'pending Mameluke adaptation'}
(H/'intake.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print('## actual death donor',source,donor['frames'],len(names),len(hnames),flush=True)
print('## recipient',dest,len(target['rigs'][rig_name]['bones']),'same rest',len(same),'different',different,flush=True)
