"""Extend R30's two rear strap ends into the actual saddle's rear leather flaps."""
import bpy, bmesh
import numpy as np
from mathutils import Vector
import horse_harness_r30 as r30


def build(stage, base):
    captured = {}
    original = r30.Builder

    class RecordingBuilder(original):
        def band(self, seeds, width, role, project=True, closed=False):
            begin = len(self.vertices)
            result = super().band(seeds, width, role, project, closed)
            if role == 'rear_crupper':
                captured['rings'] = [list(range(begin, begin+4)), list(range(len(self.vertices)-4, len(self.vertices)))]
            return result

    r30.Builder = RecordingBuilder
    try:
        state = r30.build(stage, base)
    finally:
        r30.Builder = original
    assert len(captured['rings']) == 2
    saddle = stage.kit['tack']
    role = saddle.data.attributes['R11_role']
    anchors = []
    for flank_role in (5, 6):
        ids = sorted({i for p in saddle.data.polygons if role.data[p.index].value == flank_role for i in p.vertices})
        assert ids
        z = max(saddle.data.vertices[i].co.z for i in ids)
        upper = [i for i in ids if saddle.data.vertices[i].co.z > z-.002]
        y = max(saddle.data.vertices[i].co.y for i in upper)
        rear = [i for i in upper if saddle.data.vertices[i].co.y > y-.002]
        assert len(rear) >= 2
        anchors.append(sum((saddle.data.vertices[i].co for i in rear), Vector())/len(rear))
    # The rear strap is created +X -> -X; match the actual leather flap sides.
    assert anchors[0].x > 0 and anchors[1].x < 0
    state['r31_rear_rings'] = captured['rings']
    state['r31_saddle_anchors_local'] = anchors
    state['r31_saddle_anchor_roles'] = [5, 6]
    mesh = bpy.data.meshes.new('R31_rear_connections')
    obj = bpy.data.objects.new('BR_R31_Rear_Saddle_Connections', mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = stage.sc.tt
    mesh.materials.append(state['materials'][0])
    state['r31_connections'] = obj
    return state


def apply(state, stage, base, f):
    r30.apply(state, stage, base, f)
    coords, _ = base.hc.ac.world_mesh(state['harness'])
    inv = stage.sc.tt.matrix_world.inverted()
    starts = [sum((Vector(coords[i]) for i in ring), Vector())/4 for ring in state['r31_rear_rings']]
    ends = [stage.kit['tack'].matrix_world @ p for p in state['r31_saddle_anchors_local']]
    tree = base.bm.tree_of([stage.sc.horse_mesh, stage.kit['tack']])
    bm = bmesh.new()
    checks = []
    for start, end in zip(starts, ends):
        points, normals = [], []
        for i in range(25):
            t = i/24
            p = start.lerp(end, t)
            # Keep the visible middle outside the existing blanket and horse;
            # endpoint overlap is intentional to conceal a seam at the leather.
            hit, n, _, _ = tree.find_nearest(p)
            if 0 < i < 24 and (p-hit).dot(n) < .006:
                p = hit+n*.006
            points.append(inv @ p)
            normals.append((inv.to_3x3() @ n).normalized())
        base.br.add_band(bm, points, normals, width=.038, thick=.004)
        checks.append({'strap_join_gap_mm': 1000*(stage.sc.tt.matrix_world @ points[0]-start).length,
                       'saddle_join_gap_mm': 1000*(stage.sc.tt.matrix_world @ points[-1]-end).length,
                       'start_world': list(start), 'saddle_world': list(end)})
    base.br.replace_mesh(state['r31_connections'], bm)
    bpy.context.view_layer.update()
    return checks
