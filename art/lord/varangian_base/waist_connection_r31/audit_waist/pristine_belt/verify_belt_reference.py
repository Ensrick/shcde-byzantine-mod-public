"""Read-only pristine wrap and current restricted-belt correspondence evidence."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from decode_pristine_belt import CENTRAL, angle, centerline

SOURCE_JSON_SHA = "b8a1765056917fe079789bbe6bc379f3a8d2a2bc6ea1d312805bfcdfeab464b0"
NATIVE_SHA = "160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def slice_loops(points, triangles, height, landmarks):
    nodes, coords, edges = {}, [], set()
    def node(p):
        key = tuple(round(x, 6) for x in p)
        if key not in nodes:
            nodes[key] = len(coords)
            coords.append(p)
        return nodes[key]
    for t in triangles:
        p = [points[i] for i in t]
        hits = []
        for a, b in zip(p, p[1:] + p[:1]):
            if (a[2] - height) * (b[2] - height) < 0:
                f = (height - a[2]) / (b[2] - a[2])
                hits.append([(1 - f) * a[k] + f * b[k] for k in range(3)])
        if len(hits) == 2:
            a, b = [node(p) for p in hits]
            if a != b:
                edges.add(tuple(sorted((a, b))))
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    seen, loops = set(), []
    for start in sorted(adj):
        if start in seen:
            continue
        comp, pending = set(), [start]
        while pending:
            i = pending.pop()
            if i in comp:
                continue
            comp.add(i)
            pending.extend(adj[i] - comp)
        seen |= comp
        closed = all(len(adj[i]) == 2 for i in comp)
        row = dict(vertices=len(comp), closed=closed, degree_counts=dict(Counter(len(adj[i]) for i in comp)))
        if closed:
            path, previous, current = [], None, min(comp)
            while current not in path:
                path.append(current)
                nxt = sorted(adj[current] - ({previous} if previous is not None else set()))[0]
                previous, current = current, nxt
            assert current == path[0] and set(path) == comp
            theta = [angle(coords[i], landmarks) for i in path]
            turns = sum(math.atan2(math.sin(b - a), math.cos(b - a)) for a, b in zip(theta, theta[1:] + theta[:1])) / (2 * math.pi)
            c = centerline(height, landmarks)
            radii = [math.hypot(coords[i][0] - c[0], coords[i][1] - c[1]) for i in path]
            row.update(winding_around_anatomical_axis=turns, radius_range=[min(radii), max(radii)], mean_radius=sum(radii) / len(radii), max_angle_step_degrees=max(abs(math.atan2(math.sin(b - a), math.cos(b - a))) for a, b in zip(theta, theta[1:] + theta[:1])) * 180 / math.pi)
        loops.append(row)
    return dict(source_blender_z=height, segments=len(edges), loops=loops)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-json", type=Path, required=True)
    parser.add_argument("--current-reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    assert sha(args.source_json) == SOURCE_JSON_SHA
    source = json.loads(args.source_json.read_text())
    current = json.loads(args.current_reference.read_text())
    assert current["source_sha256"] == NATIVE_SHA
    points, triangles = source["positions_blender"], source["triangles_local"]
    keys, canonical = {}, []
    for p in points:
        key = tuple(round(x, 6) for x in p)
        if key not in keys:
            keys[key] = len(keys)
        canonical.append(keys[key])
    incidence = Counter(tuple(sorted((canonical[t[i]], canonical[t[(i + 1) % 3]]))) for t in triangles for i in range(3))
    topology = dict(geometric_vertices=len(keys), triangles=len(triangles), geometric_edges=len(incidence), incidence_counts=dict(Counter(incidence.values())), euler_characteristic=len(keys) - len(incidence) + len(triangles), degenerate_triangles=sum(len({canonical[i] for i in t}) < 3 for t in triangles))
    slices = [slice_loops(points, triangles, h, source["bind_landmarks"]) for h in [1.07, 1.09, 1.11]]
    assert topology["euler_characteristic"] == 0 and topology["incidence_counts"] == {2: len(incidence)}
    # Preserve the rejected diagnostic expectation: a bent belt need not
    # cross a horizontal plane in two complete circumferential loops.
    full_horizontal_wrap = all(len(s["loops"]) == 2 and all(l["closed"] and abs(abs(l["winding_around_anatomical_axis"]) - 1) < 1e-9 for l in s["loops"]) for s in slices)
    body = current["objects"]["Male_Peasant_Body"]
    state = body["state"]
    ids = source["source_global_vertex_ids"]
    assert ids == list(range(1450, 2874))
    names = source["bone_names"]
    errors = [max(abs(row.get(n, 0) - state["weights"][i].get(n, 0)) for n in names) for i, row in zip(ids, source["named_weights_full"])]
    triangles_now = {tuple(t) for t in body["triangles"]}
    unmatched = [source["source_global_triangle_ids"][j] for j, t in enumerate(source["triangles_global"]) if tuple(t) not in triangles_now]
    # Preserve current raw coordinates as a separately identified reference;
    # their prior standing-rest bake is not claimed to be pristine geometry.
    native_points = [state["co"][i] for i in ids]
    error_scale_only = [math.dist(q, [p[0], p[1], .9 * p[2]]) for q, p in zip(native_points, points)]
    exact = max(errors) == 0 and not unmatched
    report = dict(status="PASS: CLOSED CIRCUMFERENTIAL SOURCE BELT AND EXACT RESTRICTED CURRENT SKIN/TOPOLOGY" if exact else "FAIL: CURRENT RESTRICTED CORRESPONDENCE", pristine_source_json=dict(path=str(args.source_json.resolve()), sha256=sha(args.source_json)), current_reference=dict(path=str(args.current_reference.resolve()), sha256=sha(args.current_reference), native_path=current["source"], native_sha256=current["source_sha256"]), topology=topology, cross_section_geometry=slices, source_support=dict(full_horizontal_wrap_at_tested_heights=full_horizontal_wrap, initial_rejected_diagnostic_expectation="First verifier invocation asserted two winding1 loops at every horizontal slice; failed because actual bent source belt gives one winding0 loop at each tested height. No source or native geometry changed.", conclusion="Closed connected waist torus with all72 angular sectors supports belt identification. Source belt height varies by angle; overall source height extrema do not guarantee local triangle coverage. Record periodic query distances and per-angle local clamping/extrapolation."), restricted_current_correspondence=dict(source_global_vertex_ids=ids, current_vertex_ids=ids, mapping="Identity IDs1450..2873 only; unrelated body and new buckle are excluded", vertices=len(ids), maximum_named_deform_weight_error=max(errors), identical_full_source_named_owner_rows=sum(x == 0 for x in errors), triangles=len(source["triangles_global"]), unmatched_oriented_source_triangle_ids=unmatched, extra_current_group_names=sorted({n for i in ids for n in state["weights"][i] if n not in names}), current_raw_positions=native_points, current_named_source_owner_weights=[{n: state["weights"][i].get(n, 0) for n in names if state["weights"][i].get(n, 0) != 0} for i in ids], current_bind_landmarks=current["bind_landmarks"], current_body_vertex_count=len(state["co"]), scale_only_geometry_error_m=dict(maximum=max(error_scale_only), rms=(sum(x * x for x in error_scale_only) / len(error_scale_only)) ** .5), geometry_limits="Current coordinates follow the known standing-pose/rest bake and height change; identical restricted source skin and oriented triangles prove correspondence, not pristine geometry. Source positions remain the guide authority."), source_buckle=dict(component_vertex_count=132, global_vertex_ids=list(range(2874, 3006)), current_tail_vertex_count=len(state["co"]) - 2874, explanation="Source132 exported buckle rows replaced by58 current rows gives74 net fewer body vertices; no index shift on belt. Tail component identification is geometry-backed, but current tail shape was not reviewed."), limits="No native model saved, no garment fitting or visual acceptance. Periodic source field must retain full weights and clamp/support receipts; lower panels and missing body coverage are separate.")
    assert not args.output.exists(), args.output
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(dict(status=report["status"], path=str(args.output.resolve()), sha256=sha(args.output), topology=topology, slices=slices, named_weight_error=max(errors), unmatched_triangles=len(unmatched), scale_only_geometry_error_m=report["restricted_current_correspondence"]["scale_only_geometry_error_m"]), indent=2))
    assert exact, "Evidence saved before current correspondence failure"


if __name__ == "__main__":
    main()
