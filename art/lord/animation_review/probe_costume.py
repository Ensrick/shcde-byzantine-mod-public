"""Read-only rest-space inventory for the Lord underlayer fitting correction."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
out = Path(__file__).resolve().parent / 'r0_baseline' / 'costume_probe.json'
objects = {}
for name in ['Male_Peasant_Arms', 'Male_Peasant_Feet', 'Male_Peasant_Legs'] + [
        f'Lord_{bone}_{side}_Vertical_Plates' for bone in ('lowerarm', 'calf') for side in 'lr']:
    obj = bpy.data.objects[name]
    groups = {g.index:g.name for g in obj.vertex_groups}
    counts = {g.name:0 for g in obj.vertex_groups}
    for vertex in obj.data.vertices:
        for group in vertex.groups:
            if group.weight > .1:
                counts[groups[group.group]] += 1
    objects[name] = {'vertices':len(obj.data.vertices), 'polygons':len(obj.data.polygons),
          'materials':[m.name for m in obj.data.materials],
          'modifiers':[m.type for m in obj.modifiers],
          'bounds':[[min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)] for i in range(3)],
          'nonempty_groups':{k:v for k,v in counts.items() if v}}
bones = {n:{'head':list(rig.data.bones[n].head_local), 'tail':list(rig.data.bones[n].tail_local),
            'parent':rig.data.bones[n].parent.name if rig.data.bones[n].parent else None}
         for n in ('root','pelvis','spine_03','upperarm_l','lowerarm_l','hand_l',
                   'upperarm_r','lowerarm_r','hand_r','thigh_l','calf_l','foot_l','thigh_r','calf_r','foot_r')}
out.write_text(json.dumps({'objects':objects,'bones':bones},indent=2))
print('## Lord underlayer inventory', str(out), flush=True)
