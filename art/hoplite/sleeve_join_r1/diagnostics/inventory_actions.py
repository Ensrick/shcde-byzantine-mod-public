"""Read-only: list armatures, actions (frame ranges, target rig) and NLA in a Hoplite scene."""
import bpy, json
out = {'file': bpy.data.filepath, 'armatures': [], 'actions': []}
for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        ad = o.animation_data
        out['armatures'].append({'name': o.name, 'active_action': ad.action.name if ad and ad.action else None,
                                 'nla': [(t.name, [s.action.name for s in t.strips if s.action]) for t in ad.nla_tracks] if ad else []})
for a in bpy.data.actions:
    out['actions'].append({'name': a.name, 'range': list(a.frame_range), 'users': a.users, 'fcurves': len(a.fcurves),
                           'bones': len({f.data_path.split('"')[1] for f in a.fcurves if f.data_path.startswith('pose.bones')})})
print('INVENTORY', json.dumps(out), flush=True)
