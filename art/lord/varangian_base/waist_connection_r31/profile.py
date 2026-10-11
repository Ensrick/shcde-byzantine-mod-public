"""Narrow R31 attachment profiles, derived from pinned waist field authority."""
import json
from pathlib import Path

ROOT = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SOURCE_SHA = '160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08'
FIELD_PATH = ROOT/'art/lord/varangian_base/donor_arms_r30/audit_waist/B_FIELD_PROPOSAL.json'
FIELD_SHA = '184794a2d76b2757ae6eb99dea25597694554bb20560e5842024ab98e3223f8b'
SKIRT = 'Lord_R12_Articulated_Lamellar_Skirt'

def smooth(a, b, z):
    t = max(0., min(1., (z-a)/(b-a)))
    return t*t*(3-2*t)

def field(z):
    data = json.loads(FIELD_PATH.read_text()); knots = data['field_knots']; owners = data['owners']
    if z <= knots[0][0]: return dict(zip(owners, knots[0][1]))
    for (a, x), (b, y) in zip(knots, knots[1:]):
        if z <= b:
            t = smooth(a, b, z)
            return dict(zip(owners, [(1-t)*u+t*v for u, v in zip(x, y)]))
    return dict(zip(owners, knots[-1][1]))

def upper_mount(original_state):
    """Match the upper skirt to the actual neighboring B waist, lower skin held."""
    updates = {}
    for index, (co, original) in enumerate(zip(original_state['co'], original_state['weights'])):
        z = co[2]
        if z <= .80: continue
        t = smooth(.80, .87, z); target = field(z)
        # At the lower boundary retain the R30 skin exactly. At the mount the
        # skirt and padding use the same pelvis/spine field, not unlike owners.
        weight = {n: (1-t)*original.get(n, 0)+t*target.get(n, 0) for n in set(original)|set(target)}
        updates[index] = {n: v for n, v in weight.items() if v > 1e-9}
    assert updates and min(original_state['co'][i][2] for i in updates) > .80
    return updates

def apply_weights(obj, updates):
    ids = list(updates)
    for group in obj.vertex_groups: group.remove(ids)
    for index, weights in updates.items():
        for name, value in weights.items():
            group = obj.vertex_groups.get(name)
            if group is None: group = obj.vertex_groups.new(name=name)
            group.add([index], float(value), 'REPLACE')
    obj.data.update()
