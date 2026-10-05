"""Read-only dump of padded sleeve / tunic sleeve rest geometry, rings and skin weights."""
import bpy, json, sys
from pathlib import Path
from collections import defaultdict

H = Path(__file__).resolve().parent
tag = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'r16'
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
bones = rig.data.bones
out = {'file': bpy.data.filepath}


def bone_axis(name):
    b = bones[name]
    return b.head_local.copy(), b.tail_local.copy()


for side in 'LR':
    s = side.lower()
    o = bpy.data.objects['Byzantine_Padded_Sleeve_' + side]
    me = o.data
    h, t = bone_axis('upperarm_' + s)
    lh, lt = bone_axis('lowerarm_' + s)
    axis = (t - h).normalized()
    L = (t - h).length
    # Rest positions in rig space (object parented to rig).
    M = rig.matrix_world.inverted() @ o.matrix_world
    rows = []
    for v in me.vertices:
        p = M @ v.co
        d = (p - h).dot(axis)
        r = ((p - h) - axis * d).length
        rows.append((round(d / L, 3), round(r, 4), {o.vertex_groups[g.group].name: round(g.weight, 3) for g in v.groups if g.weight > .01}))
    bucket = defaultdict(list)
    for d, r, w in rows:
        bucket[round(d, 2)].append((r, w))
    rings = []
    for d in sorted(bucket):
        rs = [x[0] for x in bucket[d]]
        wsum = defaultdict(float)
        for _, w in bucket[d]:
            for k, x in w.items():
                wsum[k] += x / len(bucket[d])
        rings.append({'t_upperarm': d, 'n': len(rs), 'radius_mean': round(sum(rs) / len(rs), 4), 'weights': {k: round(x, 3) for k, x in wsum.items()}})
    edges = defaultdict(int)
    for e in me.edges:
        edges[tuple(sorted(e.vertices))] += 1
    face_count = defaultdict(int)
    for f in me.polygons:
        for k in f.edge_keys:
            face_count[tuple(sorted(k))] += 1
    boundary = [k for k in edges if face_count[k] == 1]
    bverts = sorted({i for k in boundary for i in k})
    out['sleeve_' + s] = {'verts': len(me.vertices), 'faces': len(me.polygons), 'upperarm_len': L, 'rings': rings,
                          'boundary_vertex_count': len(bverts),
                          'boundary_t': sorted({rows[i][0] for i in bverts}),
                          'modifiers': [(m.name, m.type, getattr(m, 'thickness', None), getattr(m, 'offset', None), getattr(m, 'levels', None), getattr(m, 'render_levels', None)) for m in o.modifiers],
                          'groups': [g.name for g in o.vertex_groups]}

# Tunic (Male_Peasant_Body) faces near each upper arm: material, distance along arm, weights.
body = bpy.data.objects['Male_Peasant_Body']
me = body.data
M = rig.matrix_world.inverted() @ body.matrix_world
for side in 'lr':
    h, t = bone_axis('upperarm_' + side)
    axis = (t - h).normalized()
    L = (t - h).length
    hist = defaultdict(lambda: defaultdict(int))
    wts = defaultdict(lambda: defaultdict(float))
    cnt = defaultdict(int)
    for f in me.polygons:
        c = M @ f.center
        d = (c - h).dot(axis)
        r = ((c - h) - axis * d).length
        if -.3 * L < d < 1.1 * L and r < .09:
            k = round(d / L, 1)
            hist[k][me.materials[f.material_index].name] += 1
            for vi in f.vertices:
                cnt[k] += 1
                for g in me.vertices[vi].groups:
                    if g.weight > .01:
                        wts[k][body.vertex_groups[g.group].name] += g.weight
    out['tunic_near_upperarm_' + side] = {str(k): {'materials': dict(hist[k]), 'weights': {n: round(x / cnt[k], 3) for n, x in sorted(wts[k].items(), key=lambda kv: -kv[1])[:5]}} for k in sorted(hist)}

# Arm skin coverage along the upper arm (mask modifier result is evaluated, raw is data).
arms = bpy.data.objects['Male_Peasant_Arms']
for side in 'lr':
    h, t = bone_axis('upperarm_' + side)
    axis = (t - h).normalized()
    L = (t - h).length
    hist = defaultdict(int)
    for v in arms.data.vertices:
        p = rig.matrix_world.inverted() @ arms.matrix_world @ v.co
        d = (p - h).dot(axis)
        r = ((p - h) - axis * d).length
        if -.3 * L < d < 1.1 * L and r < .09:
            hist[round(d / L, 1)] += 1
    out['arm_skin_raw_near_upperarm_' + side] = dict(sorted(hist.items()))
    mk = [m for m in arms.modifiers if m.type == 'MASK']
    out['arm_mask'] = [(m.vertex_group, m.invert_vertex_group, m.threshold) for m in mk]

# Deform chain / constraints for the upper arm.
pb = rig.pose.bones
out['constraints'] = {n: [(c.type, getattr(c, 'subtarget', None), c.influence) for c in pb[n].constraints] for n in ['clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r'] if n in pb}
(H / 'out' / f'sleeve_mesh_{tag}.json').write_text(json.dumps(out, indent=1))
print('SLEEVE_MESH_DONE', flush=True)
