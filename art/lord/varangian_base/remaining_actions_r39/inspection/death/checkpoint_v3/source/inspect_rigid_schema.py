from pathlib import Path
import json
p=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json')
d=json.loads(p.read_text(encoding='utf-8'));print(d.keys())
for o in d['objects']:
    if o['name'] in ('Ground','Lord_Mace','Lord_R30_Scale_lower_l','Lord_R14_Lamellar_Torso','Lord_R36_Roughened_Helmet','Varangian_Armour_BG'):print(json.dumps(o))
print('rigid count',sum(o.get('parent_bone')!='' and not any(m['type']=='ARMATURE' for m in o.get('modifiers',[])) for o in d['objects']))
