"""R51c: shared per-phase recorder for the Cataphract-vs-Mameluke comparison (rider feet, stirrups, horse frame)."""
import bpy
import numpy as np


def evaluated(ob):
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh()
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); e.to_mesh_clear(); return q


def components(ob):
    """Connected vertex components of the evaluated mesh (topology is constant over the gait)."""
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg); me = e.to_mesh()
    n = len(me.vertices); parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for ed in me.edges:
        a, b = find(ed.vertices[0]), find(ed.vertices[1])
        if a != b: parent[a] = b
    e.to_mesh_clear()
    return np.array([find(i) for i in range(n)])


def record(apply, phases, rig, horse, tack, boots, extra=None):
    """apply(phase) poses the scene. Returns per-phase arrays (world space)."""
    rows = {k: [] for k in ('pelvis', 'foot_l', 'foot_r', 'ball_l', 'ball_r', 'tack', 'boots', 'horse_heads', 'torso2')}
    names = [b.name for b in horse.pose.bones]
    for phase in phases:
        apply(phase)
        W = rig.matrix_world
        rows['pelvis'].append(list(W @ rig.pose.bones['pelvis'].head))
        for s in 'lr':
            rows['foot_' + s].append(list(W @ rig.pose.bones['foot_' + s].head))
            rows['ball_' + s].append(list(W @ rig.pose.bones['ball_' + s].head))
        rows['tack'].append(evaluated(tack)); rows['boots'].append(evaluated(boots))
        rows['horse_heads'].append([list(horse.matrix_world @ b.head) for b in horse.pose.bones])
        rows['torso2'].append(np.array(horse.matrix_world @ horse.pose.bones['Torso2'].matrix))
        if extra:
            for k, f in extra.items(): rows.setdefault(k, []).append(f())
    out = {k: np.array(v) for k, v in rows.items()}
    out['tack_component'] = components(tack)
    return out, names
