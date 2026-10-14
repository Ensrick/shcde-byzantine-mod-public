"""Actual native hand/mace safety at one evaluated death phase.

Initialize CriticalSurfaces on the unchanged original hand object at frame240.
observe accepts actual evaluated world vertices/triangles, never skin predictions.
No attachment, palm, armor-seam, inherited-contact or near-count exemption exists.
Native BVH overlap uses Blender4.4's triangle callback (not only leaf bounds):
https://github.com/blender/blender/blob/v4.4.0/source/blender/python/mathutils/mathutils_bvhtree.cc
Closed-volume tests reuse the solid-angle formula in closed_surface_clearance_r8h;
no convex approximation, rounded welding, proxy closure or plane-sign guess.
"""
import hashlib
import json
import numpy as np

TARGET_ROLES = frozenset(('body_or_equipment', 'waist_or_skirt', 'head_or_helmet', 'neck'))
FINGERS = ('thumb_', 'index_', 'middle_', 'ring_', 'pinky_')


def _require(value, message):
    if not value:
        raise ValueError(message)


def _bbox(points):
    return np.array((points.min(axis=0), points.max(axis=0)))


def _relation(a, b):
    if np.any(a[1] < b[0]) or np.any(b[1] < a[0]):
        return 'EXACT_AABB_DISJOINT'
    if np.all(a[0] >= b[0]) and np.all(a[1] <= b[1]):
        return 'FIRST_AABB_WITHIN_SECOND'
    if np.all(b[0] >= a[0]) and np.all(b[1] <= a[1]):
        return 'SECOND_AABB_WITHIN_FIRST'
    return 'AABB_OVERLAP'


def _topology(vertices, triangles, ids):
    """Exact-coordinate welding only; components share actual welded edges."""
    unique, remap = np.unique(vertices, axis=0, return_inverse=True)
    welded = remap[triangles]
    parents = np.arange(len(triangles))
    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = int(parents[i])
        return i
    edges = {}
    for i, tri in enumerate(welded):
        for a, b in zip(tri, np.roll(tri, -1)):
            edge = tuple(sorted((int(a), int(b))))
            entries = edges.setdefault(edge, [])
            if entries:
                parents[root(i)] = root(entries[0][0])
            entries.append((i, 1 if a < b else -1))
    groups = {}
    for i in range(len(triangles)):
        groups.setdefault(root(i), []).append(i)
    components = []
    for indices in groups.values():
        indices = np.array(indices, dtype=int)
        subset = triangles[indices]
        members = set(indices.tolist())
        own_edges = [(edge, entries) for edge, entries in edges.items() if entries[0][0] in members]
        boundary = [edge for edge, entries in own_edges if len(entries) == 1]
        nonmanifold = [edge for edge, entries in own_edges if len(entries) != 2]
        orientation = [edge for edge, entries in own_edges if len(entries) == 2 and sum(v for _, v in entries) != 0]
        xyz = vertices[subset]
        degenerate = np.flatnonzero(np.linalg.norm(np.cross(xyz[:, 1]-xyz[:, 0], xyz[:, 2]-xyz[:, 0]), axis=1) <= 1e-12)
        proof = dict(exact_coordinate_weld=True, weld_tolerance_m=0.0,
                     original_vertex_ids=np.unique(subset).tolist(),
                     welded_vertex_count=int(len(np.unique(welded[indices]))),
                     triangle_ids=ids[indices].tolist(), edge_count=len(own_edges),
                     boundary_edges_welded_ids=[list(e) for e in boundary],
                     non_two_incidence_edges_welded_ids=[list(e) for e in nonmanifold],
                     inconsistent_orientation_edges_welded_ids=[list(e) for e in orientation],
                     degenerate_triangle_ids=ids[indices[degenerate]].tolist(),
                     closed_oriented_nondegenerate=not(nonmanifold or orientation or len(degenerate)))
        components.append(dict(indices=indices, triangles=subset, ids=ids[indices],
                               welded_vertices=unique, welded_triangles=welded[indices],
                               bbox=_bbox(vertices[np.unique(subset)]),
                               representative=xyz[0].mean(axis=0),
                               representative_triangle=int(ids[indices[0]]), proof=proof))
    return dict(exact_welded_vertices=unique, components=components,
                original_vertex_count=len(vertices), exact_welded_vertex_count=len(unique))


class _Surface:
    def __init__(self, name, vertices, triangles, ids=None):
        self.name = name
        self.vertices = np.asarray(vertices, dtype=float)
        self.triangles = np.asarray(triangles, dtype=np.int32)
        _require(self.vertices.ndim == 2 and self.vertices.shape[1] == 3 and len(self.vertices), 'Empty/invalid physical vertices '+name)
        _require(self.triangles.ndim == 2 and self.triangles.shape[1] == 3 and len(self.triangles), 'Empty/invalid physical triangles '+name)
        _require(np.isfinite(self.vertices).all() and self.triangles.min() >= 0 and self.triangles.max() < len(self.vertices), 'Nonfinite/unmapped actual surface '+name)
        self.ids = np.arange(len(self.triangles), dtype=int) if ids is None else np.asarray(ids, dtype=int)
        self._tree = None
        self.bbox = _bbox(self.vertices[np.unique(self.triangles)])
        self.topology = None
    @property
    def tree(self):
        from mathutils.bvhtree import BVHTree
        if self._tree is None:
            self._tree = BVHTree.FromPolygons(self.vertices.tolist(), self.triangles.tolist(), all_triangles=True)
        return self._tree
    def components(self):
        if self.topology is None:
            self.topology = _topology(self.vertices, self.triangles, self.ids)
        return self.topology['components']
    def component_tree(self, component):
        from mathutils.bvhtree import BVHTree
        if 'tree' not in component:
            # Exact duplicated seam coordinates must share native vertex IDs
            # here, so the native self-overlap test recognizes adjacent edges.
            component['tree'] = BVHTree.FromPolygons(component['welded_vertices'].tolist(), component['welded_triangles'].tolist(), all_triangles=True)
        return component['tree']
    def signed(self, component, point):
        from mathutils import Vector
        tree = self.component_tree(component)
        nearest, normal, face, distance = tree.find_nearest(Vector(point))
        _require(face is not None and distance is not None, 'Closed actual component lacks nearest surface')
        if distance < 1e-7:
            return dict(status='AMBIGUOUS_ON_BOUNDARY', nearest_triangle_id=int(component['ids'][face]), distance_m=float(distance))
        shifted = self.vertices[component['triangles']] - point
        a, b, c = shifted[:, 0], shifted[:, 1], shifted[:, 2]
        la, lb, lc = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1), np.linalg.norm(c, axis=1)
        numerator = np.einsum('ij,ij->i', a, np.cross(b, c))
        denominator = la*lb*lc + np.einsum('ij,ij->i', a, b)*lc + np.einsum('ij,ij->i', b, c)*la + np.einsum('ij,ij->i', c, a)*lb
        winding = abs(float((2*np.arctan2(numerator, denominator)).sum()))/(4*np.pi)
        if not np.isfinite(winding) or min(winding, abs(winding-1)) >= 1e-5:
            return dict(status='AMBIGUOUS_WINDING', winding=winding, distance_m=float(distance))
        return dict(status='INSIDE' if winding > .5 else 'OUTSIDE', winding=winding,
                    signed_distance_m=float(-distance if winding > .5 else distance),
                    nearest_triangle_id=int(component['ids'][face]), nearest_world=list(nearest))


class CriticalSurfaces:
    def __init__(self, hand_object, role_records):
        records = list(role_records.values()) if isinstance(role_records, dict) else list(role_records)
        self.roles = {r['name']: r for r in records}
        self.hand_name = hand_object.name
        _require(hand_object.type == 'MESH' and self.hand_name in self.roles, 'Actual original typed hand mesh required')
        self.vertex_count = len(hand_object.data.vertices)
        _require(self.vertex_count == self.roles[self.hand_name]['world_vertices'], 'Original evaluated/raw hand identity count mismatch')
        modifiers = [m for m in hand_object.modifiers if m.show_viewport or m.show_render]
        _require(len(modifiers) == 1 and modifiers[0].type == 'ARMATURE' and modifiers[0].use_deform_preserve_volume and modifiers[0].object is not None,
                 'Actual original topology-preserving DQS hand binding required')
        names = [g.name for g in hand_object.vertex_groups]
        group_ids = {s: {i for i, n in enumerate(names) if n == 'hand_'+s or (n.startswith(FINGERS) and n.endswith('_'+s))} for s in ('l', 'r')}
        self.hand_masks = {s: np.zeros(self.vertex_count, dtype=bool) for s in ('l', 'r')}
        positive_groups = {s: set() for s in ('l', 'r')}
        raw_membership = []
        for v in hand_object.data.vertices:
            members = []
            for g in v.groups:
                _require(g.group < len(names) and np.isfinite(g.weight), 'Invalid actual source hand membership')
                members.append((int(g.group), float(g.weight)))
                if g.weight > 0:
                    for s in ('l', 'r'):
                        if g.group in group_ids[s]:
                            self.hand_masks[s][v.index] = True
                            positive_groups[s].add(g.group)
            raw_membership.append(members)
        _require(all(mask.any() for mask in self.hand_masks.values()), 'Both genuine original hand/finger sides required')
        _require(not np.any(self.hand_masks['l'] & self.hand_masks['r']), 'Cross-side genuine hand influences unsupported')
        self.targets = sorted(n for n, r in self.roles.items() if r['role'] in TARGET_ROLES and r.get('world_vertices', 0) > 0)
        _require(self.targets and 'Lord_Mace' in self.roles, 'Actual original body/head and full mace role set required')
        self.domain = dict(hand_object=self.hand_name, source_raw_vertex_count=self.vertex_count,
                           source_group_names=names, positive_hand_finger_group_names={s: [names[i] for i in sorted(ids)] for s, ids in positive_groups.items()},
                           genuine_vertex_count={s: int(m.sum()) for s, m in self.hand_masks.items()},
                           source_actual_membership_sha256=hashlib.sha256(json.dumps([names, raw_membership], separators=(',', ':')).encode()).hexdigest(),
                           hand_triangle_selection='ANY actual positive hand/finger-influenced vertex; includes transitions, no guessed palm/cuff exclusion',
                           mace_triangle_selection='ALL actual current full mace triangles', target_objects=self.targets,
                           target_roles=sorted(TARGET_ROLES), intended_hand_mace_grasp_is_separate=True,
                           no_attachment_or_armor_seam_waivers=True)

    def _containment(self, query, volume, direction, relation, closed, unsupported):
        for vi, vc in enumerate(volume.components()):
            proof = vc['proof']
            if not proof['closed_oriented_nondegenerate']:
                unsupported.append(dict(query=query.name, volume=volume.name, direction=direction, component=vi,
                                        status='OPEN_NONMANIFOLD_UNORIENTED_OR_DEGENERATE; no volume proof',
                                        bbox_relation=relation, edge_proof_reference=[volume.name, vi]))
                continue
            tree = volume.component_tree(vc)
            if 'self_pairs' not in vc:
                vc['self_pairs'] = tree.overlap(tree)
            self_pairs = vc['self_pairs']
            if self_pairs:
                unsupported.append(dict(query=query.name, volume=volume.name, direction=direction, component=vi,
                                        status='ACTUAL_COMPONENT_SELF_INTERSECTION; no embedded volume proof',
                                        bbox_relation=relation, edge_proof_reference=[volume.name, vi],
                                        self_triangle_pairs=[[int(vc['ids'][a]), int(vc['ids'][b])] for a, b in self_pairs]))
                continue
            for qi, qc in enumerate(query.components()):
                bbox = _relation(qc['bbox'], vc['bbox'])
                row = dict(query=query.name, volume=volume.name, direction=direction, query_component=qi,
                           volume_component=vi, bbox_relation=bbox, representative_world=qc['representative'].tolist(),
                           representative_triangle_id=qc['representative_triangle'], volume_edge_proof_reference=[volume.name, vi])
                if bbox == 'EXACT_AABB_DISJOINT':
                    row['status'] = 'OUTSIDE_BY_EXACT_AABB'
                else:
                    row.update(volume.signed(vc, qc['representative']))
                if row['status'].startswith('AMBIGUOUS'):
                    unsupported.append(row)
                else:
                    closed.append(row)

    def observe(self, surface_dict, frame):
        _require(self.hand_name in surface_dict and 'Lord_Mace' in surface_dict, 'Actual hands and full mace missing')
        for n in self.targets:
            _require(n in surface_dict, 'Original nonempty physical target disappeared '+n)
        hv, ht = surface_dict[self.hand_name]
        hv, ht = np.asarray(hv), np.asarray(ht)
        _require(len(hv) == self.vertex_count, 'Actual hand2272/source vertex identity changed')
        _require(ht.ndim == 2 and ht.shape[1] == 3 and ht.min() >= 0 and ht.max() < self.vertex_count, 'Unmapped actual hand triangle indices')
        critical = []
        for s, mask in self.hand_masks.items():
            ids = np.flatnonzero(np.any(mask[ht], axis=1))
            _require(len(ids), 'Actual genuine hand triangles absent '+s)
            critical.append(_Surface(self.hand_name+'/'+s, hv, ht[ids], ids))
        mv, mt = surface_dict['Lord_Mace']
        _require(len(mv) == self.roles['Lord_Mace']['world_vertices'], 'Full actual mace vertex coverage changed')
        critical.append(_Surface('Lord_Mace', mv, mt))
        targets = {n: _Surface(n, *surface_dict[n]) for n in self.targets}
        crossings, closed, unsupported, pairs = [], [], [], []
        for part in critical:
            for target in targets.values():
                relation = _relation(part.bbox, target.bbox)
                pair = dict(part=part.name, target=target.name, bbox_relation=relation,
                            actual_part_triangle_count=len(part.triangles), actual_target_triangle_count=len(target.triangles))
                pairs.append(pair)
                if relation == 'EXACT_AABB_DISJOINT':
                    pair['status'] = 'SEPARATE_BY_EXACT_AABB; no volume assumption needed'
                    continue
                overlap = part.tree.overlap(target.tree)
                if overlap:
                    witnesses = [dict(part_triangle_id=int(part.ids[a]), target_triangle_id=int(target.ids[b]),
                                      part_vertex_ids=part.triangles[a].tolist(), target_vertex_ids=target.triangles[b].tolist(),
                                      part_world_triangle=part.vertices[part.triangles[a]].tolist(),
                                      target_world_triangle=target.vertices[target.triangles[b]].tolist()) for a, b in overlap]
                    crossings.append(dict(part=part.name, target=target.name, pair_count=len(witnesses), witnesses=witnesses))
                    pair['status'] = 'HARD_REFUSAL actual native triangle crossings; no source/armor waiver'
                    continue
                pair['status'] = 'NO_NATIVE_TRIANGLE_CROSSING; bidirectional containment checked/disclosed'
                self._containment(part, target, 'CRITICAL_IN_TARGET', relation, closed, unsupported)
                self._containment(target, part, 'TARGET_IN_CRITICAL', relation, closed, unsupported)
        inside = [r for r in closed if r['status'] == 'INSIDE']
        closure_records = {s.name: [c['proof'] for c in s.components()] for s in critical+list(targets.values()) if s.topology is not None}
        return dict(native_frame=float(frame), checked_domain=self.domain, actual_pairs=pairs,
                    critical_crossings=crossings, containment_failures=inside,
                    geometric_refusal=bool(crossings or inside), containment_closed=closed,
                    containment_unsupported=unsupported, closure_records=closure_records,
                    limits='Actual single evaluated phase only. Every native BVH crossing/closed containment refuses; no inherited/seam exemptions. Open/nonmanifold/self-intersecting/ambiguous volumes unsupported. No continuous or independent coplanar-contact certificate. Caller decides unsupported-volume policy and must cover every required phase.')


def regression():
    """Small native BVH/closed/open fixtures for the next authorized caller."""
    v = np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]], dtype=float)
    t = np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]], dtype=int)
    outer = _Surface('fixture_outer', v, t)
    _require(len(outer.components()) == 1 and outer.components()[0]['proof']['closed_oriented_nondegenerate'], 'Closed fixture rejected')
    _require(outer.signed(outer.components()[0], np.zeros(3))['status'] == 'INSIDE', 'Closed containment fixture missed')
    _require(outer.signed(outer.components()[0], np.array([2.,0,0]))['status'] == 'OUTSIDE', 'Outside fixture classified inside')
    _require(outer.signed(outer.components()[0], np.array([1.,0,0]))['status'] == 'AMBIGUOUS_ON_BOUNDARY', 'Boundary fixture falsely certified')
    opened = _Surface('fixture_open', v, t[:-1])
    _require(not opened.components()[0]['proof']['closed_oriented_nondegenerate'], 'Open fixture falsely certified')
    crossing = _Surface('fixture_crossing', v + np.array([1.5,0,0]), t)
    _require(bool(outer.tree.overlap(crossing.tree)), 'Actual native crossing fixture missed')
    inner = _Surface('fixture_inner', v*.25, t)
    _require(not outer.tree.overlap(inner.tree), 'Contained fixture mistaken for crossing')
    # Exercise the real component/self-overlap path, not just signed(). A
    # valid closed cube must not become unsupported because of adjacent faces.
    checker = CriticalSurfaces.__new__(CriticalSurfaces)
    closed, unsupported = [], []
    checker._containment(inner, outer, 'CRITICAL_IN_TARGET', _relation(inner.bbox, outer.bbox), closed, unsupported)
    _require(not unsupported and len(closed) == 1 and closed[0]['status'] == 'INSIDE', 'Actual closed containment/self-overlap path failed')
    reverse, reverse_unsupported = [], []
    checker._containment(outer, inner, 'TARGET_IN_CRITICAL', _relation(outer.bbox, inner.bbox), reverse, reverse_unsupported)
    _require(not reverse_unsupported and len(reverse) == 1 and reverse[0]['status'] == 'OUTSIDE', 'Actual reverse containment path failed')
    # Three critical synthetic surfaces lie outside the body box. The public
    # observe path must prove separation without requesting any volume closure.
    checker.hand_name = 'fixture_hands'
    checker.vertex_count = 16
    checker.hand_masks = {'l': np.arange(16) < 8, 'r': np.arange(16) >= 8}
    checker.roles = {'Lord_Mace': {'world_vertices': 8}}
    checker.targets = ['fixture_body']
    checker.domain = {'synthetic_fixture_only': True}
    hands = np.vstack((v + [4,0,0], v + [8,0,0]))
    hand_tris = np.vstack((t, t+8))
    separated = checker.observe({'fixture_hands': (hands, hand_tris),
                                 'Lord_Mace': (v+[12,0,0], t), 'fixture_body': (v,t)}, 0)
    _require(not separated['geometric_refusal'] and not separated['containment_closed']
             and not separated['containment_unsupported'] and not separated['closure_records'],
             'Disjoint fixture made an unnecessary volume assumption')
    _require(len(separated['actual_pairs']) == 3 and all(r['bbox_relation'] == 'EXACT_AABB_DISJOINT' for r in separated['actual_pairs']), 'Full disjoint critical domain not covered')
    return dict(status='PASS native separated/intersecting/contained/open/boundary fixtures',
                actual_bidirectional_containment_path=True, exact_aabb_separation_without_volume_assumptions=True,
                no_actor_acceptance=True)
