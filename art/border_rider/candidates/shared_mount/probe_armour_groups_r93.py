"""R93 probe only: bone weights on the armour behind BR_R89_Display_Warrior_Part_Upper.

Open review/mantle_round_r92/_work/segmented/riding_shot_capture.blend. Lists
the armour source's vertex groups, how many vertices each dominates, and which
groups dominate the Strips/Shoulder/Tunic/Hood material vertices.
Writes review/collar_clearance_r93/armour_groups.json. No edits.
"""
import sys,json
from collections import Counter,defaultdict
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'review/collar_clearance_r93'

def main():
    display=bpy.data.objects['BR_R89_Display_Warrior_Part_Upper']
    source=bpy.data.objects[display['source_object']]
    names={g.index:g.name for g in source.vertex_groups}
    dominant=[]
    for v in source.data.vertices:
        # Weights can reference deleted groups; only existing groups count.
        best=max((g for g in v.groups if g.group in names),key=lambda g:g.weight,default=None)
        dominant.append(names[best.group] if best else None)
    assert len(display.data.vertices)==len(source.data.vertices),(len(display.data.vertices),len(source.data.vertices))
    slots=[s.material.name if s.material else None for s in source.material_slots]
    by_material=defaultdict(Counter)
    for p in source.data.polygons:
        for i in p.vertices:by_material[slots[p.material_index]][dominant[i]]+=1
    result=dict(source=source.name,vertices=len(source.data.vertices),
        groups=dict(Counter(dominant).most_common()),
        by_material={m:dict(c.most_common(8)) for m,c in by_material.items()},
        modifiers=[(m.name,m.type) for m in source.modifiers])
    OUT.mkdir(exist_ok=True)
    (OUT/'armour_groups.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('## R93 armour groups',result['groups'],flush=True)

if __name__=='__main__':main()
