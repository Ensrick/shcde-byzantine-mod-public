import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
"""Restore pre-donor torso without reverting later head or wrist changes."""
from checks import *
contract=json.loads((HERE/'edit_contract.json').read_text())
base=Path(contract['source']);original=Path(contract['restore_from'])
assert Path(bpy.data.filepath).resolve()==base.resolve() and sha(base)==contract['source_sha256']
assert sha(original)==contract['restore_from_sha256']
protected=[o for o in bpy.data.objects if o.name not in REMOVE|RESTORE]
digest=beard_variant.protected_digest(protected)
removed={n:{'vertices':len(bpy.data.objects[n].data.vertices),'faces':len(bpy.data.objects[n].data.polygons)} for n in REMOVE}
assert all(r['faces']>0 for r in removed.values())
assert removed['Hoplite_Guard_Torso']['faces']==60360
for n in REMOVE:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
body=bpy.data.objects['Male_Peasant_Body']
mask=body.modifiers.get('Original skirt only');group=body.vertex_groups.get('Guard_Restore_Original_Skirt')
assert mask and mask.type=='MASK' and group and mask.vertex_group==group.name
body.modifiers.remove(mask);body.vertex_groups.remove(group)
for n in RESTORE:
 o=bpy.data.objects[n];o.hide_render=False;o.hide_viewport=False
bpy.context.view_layer.update()
assert beard_variant.protected_digest(protected)==digest
restored=original_matches(original)
assert 'Byzantine_Mail_Gorget' not in bpy.data.objects
assert not any(o.name.startswith('Hoplite_Guard_') for o in bpy.data.objects)
candidate=HERE/'hoplite_original_torso_restored.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
old=json.loads((base.parent/'manifest.json').read_text())
m={'object':beard_variant.OBJECT,'variant':'black_beard','candidate':str(candidate),'candidate_sha256':sha(candidate),
   'source':str(base),'source_sha256':sha(base),'restore_from':str(original),'restore_from_sha256':sha(original),
   'removed':removed,'restored':restored,'protected_object_sha256':digest,'builder_sha256':sha(HERE/'build.py'),
   'actions':old['actions'],'status':'Author requests pre-donor torso restored. Restoration implemented; appearance review pending. Approved gait timing, shortened helmet mail and R3 wrist retained. No atlas/install.'}
(HERE/'manifest.json').write_bytes(json.dumps(m,indent=2).encode())
print('## Original torso restored exactly; donor objects removed; protected objects and pose unchanged',flush=True)
