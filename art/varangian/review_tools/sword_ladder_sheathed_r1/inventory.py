"""Read-only native equipment audit for the author's four-limb climb correction."""
import bpy,json,sys,hashlib
from pathlib import Path
R=Path(__file__).absolute().parents[4];O=R/'art/varangian/review/sword_ladder_sheathed_r1';O.mkdir(parents=True,exist_ok=True)
old=R/'art/varangian/review/sword_remaining_overnight_r1/climb_r3';m=json.loads((old/'manifest.json').read_text());p=old/m['candidate'];assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update()
def info(o):return dict(name=o.name,type=o.type,visible=not o.hide_render,parent=o.parent.name if o.parent else None,parent_bone=o.parent_bone,dimensions=list(o.dimensions),world=[list(x) for x in o.matrix_world],vertices=len(o.data.vertices) if o.type=='MESH' else None,materials=[x.name for x in o.data.materials] if o.type=='MESH' else [])
all_objects=[info(o) for o in sc.objects];sheaths=[x for x in all_objects if any(n in x['name'].lower() for n in ('scabbard','sheath'))]
donor=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-arm-r94/dense_curve_preserved/vanguard_ladder_arm_r94.blend');assert hashlib.sha256(donor.read_bytes()).hexdigest()=='45e29d189196e2fb5a9c8399610edbecef24d7e43e57094b263ee94473f48c9b'
with bpy.data.libraries.load(str(donor),link=False) as (a,b):b.objects=[n for n in a.objects if 'Scabbard' in n or n=='Vanguard_Sword']
parts=b.objects
for o in parts:sc.collection.objects.link(o)
bpy.context.view_layer.update();equipment=[info(o) for o in parts]
record=dict(source_sha256=m['candidate_sha256'],current_sheaths=sheaths,current_equipment=[x for x in all_objects if any(n in x['name'] for n in ('Weapon','Shield'))],donor=str(donor),donor_equipment=equipment,objects=all_objects)
(O/'inventory.json').write_text(json.dumps(record,indent=2));print('CURRENT_SHEATHS',sheaths,flush=True);print('CURRENT_EQUIPMENT',record['current_equipment'],flush=True);print('DONOR_EQUIPMENT',equipment,flush=True)
