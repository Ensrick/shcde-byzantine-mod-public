"""Read-only attachment inspection; never saves the approved source."""
import bpy, json
o = bpy.data.objects['Sol_Hand_Siphon']
print('## DEVICE', json.dumps(dict(o.items()), default=str))
print('## CHILDREN', [(c.name, c.type, list(c.location)) for c in o.children])
print('## GROUPS', [(g.name, g.index) for g in o.vertex_groups])
print('## MATERIALS', [m.name for m in o.data.materials])
print('## BOUNDS', [[min(v.co[i] for v in o.data.vertices), max(v.co[i] for v in o.data.vertices)] for i in range(3)])
