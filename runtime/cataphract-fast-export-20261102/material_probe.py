"""Owned, finite source/material inspection; optional native fields come later.

The supervisor must release an explicit token after assigning the hard Job
budget. No .blend is saved, no bank is written and no application is installed.
"""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def validate_start(token, process_id, parent_id, job, now):
    if (token.get('schema') != 'cat-fast-pilot-start/1'
            or type(token.get('pid')) is not int or token['pid'] != process_id
            or token.get('supervisorPid') != parent_id):
        raise RuntimeError('Start token does not identify this supervised worker')
    budget = token.get('jobCommitLimitBytes')
    if (type(budget) is not int or not 0 < budget <= 6 * 2**30
            or not job.get('jobMemoryLimitEnabled')
            or job.get('jobMemoryLimit') != budget):
        raise RuntimeError('Worker has no matching hard Job commit budget')
    age = now - datetime.fromisoformat(token['issuedUtc']).timestamp()
    if not 0 <= age <= 600:
        raise RuntimeError('Start token is not fresh')
    return budget


def await_start(path):
    deadline = time.monotonic() + 30
    while not path.exists():
        if time.monotonic() >= deadline:
            raise RuntimeError('Supervisor did not release the bounded-worker token')
        time.sleep(.05)
    probe_path = HERE.parent / 'cataphract-export-speed-20261029/system_probe.py'
    spec = importlib.util.spec_from_file_location('cat_fast_worker_budget_probe', probe_path)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    job = probe.MemoryProbe().startup['currentJob']
    validate_start(json.loads(path.read_text(encoding='utf-8')), os.getpid(),
                   os.getppid(), job, time.time())


def scalar(value):
    if isinstance(value, (str, bool, int, float)) or value is None:
        return value
    try:
        return [float(x) for x in value]
    except (TypeError, ValueError):
        return None


def material_description(material):
    result = dict(name=material.name, nodes=[], links=[])
    if not material.use_nodes:
        result['diffuse_color'] = scalar(material.diffuse_color)
        return result
    for node in material.node_tree.nodes:
        row = dict(name=node.name, type=node.bl_idname, inputs=[])
        for key in ('operation', 'blend_type', 'data_type', 'attribute_name',
                    'interpolation', 'projection', 'extension', 'distribution'):
            if hasattr(node, key):
                row[key] = scalar(getattr(node, key))
        if node.type == 'TEX_IMAGE' and node.image:
            image = node.image
            row['image'] = dict(name=image.name, size=list(image.size),
                                colorspace=image.colorspace_settings.name,
                                alpha_mode=image.alpha_mode, filepath=image.filepath)
        for index, socket in enumerate(node.inputs):
            row['inputs'].append(dict(index=index, name=socket.name,
                linked=socket.is_linked,
                default=scalar(socket.default_value) if hasattr(socket, 'default_value') else None))
        result['nodes'].append(row)
    for link in material.node_tree.links:
        result['links'].append(dict(source=link.from_node.name,
            source_socket=link.from_socket.identifier, target=link.to_node.name,
            target_socket=link.to_socket.identifier))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--start-token', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--scratch', required=True, type=Path)
    parser.add_argument('--action', default='lance_walk')
    parser.add_argument('--phase', type=int, default=96)
    parser.add_argument('--cases', nargs='+', default=['horse_Bay', 'horse_White'])
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    await_start(args.start_token)
    out = args.out.resolve()
    if not out.is_relative_to((ROOT / '_work').resolve()):
        raise ValueError('Inspection evidence must stay in the owned project work area')
    out.mkdir(parents=True, exist_ok=True)
    if (out / 'INSPECTION.json').exists():
        raise ValueError('Retain previous inspection evidence')
    sys.path.insert(0, str(HERE))
    from selective import SelectiveCapture
    frozen = ROOT / 'art/cataphract/production/full_variants_20261028'
    item = next(x for x in json.loads((frozen / 'inputs.json').read_text(encoding='utf-8'))['actions']
                if x['action'] == args.action)
    if not 0 <= args.phase < item['phases']:
        raise ValueError('Phase outside the frozen source action')
    before = time.monotonic()
    capture = SelectiveCapture(item, args.scratch, selected=args.cases)
    constructed = time.monotonic()
    materials, cases = {}, {}
    for key, case in capture.cases.items():
        role_objects = {name: [m.name if m else None for m in case['slots'][name]]
                        for name in case['objects'] if case['groups'][name] == case['role']}
        cases[key] = dict(role=case['role'], role_objects=role_objects,
                          full_context_objects=len(case['objects']))
        for name in role_objects:
            for material in case['slots'][name]:
                if material and material.name not in materials:
                    materials[material.name] = material_description(material)
    capture.snapshot(item['frames'][args.phase])
    capture.assert_render_isolation()
    snapshotted = time.monotonic()
    geometry = {name: dict(vertices=len(capture.points[name]),
                           triangles=len(capture.triangles[name])) for name in capture.sources}
    guard = capture.verify()
    result = dict(schema='cat-fast-source-inspection/1', action=args.action,
        phase=args.phase, source_frame=item['frames'][args.phase], cases=cases,
        materials=materials, geometry=geometry, source_guard=guard,
        material_scope='Selected camera-role materials only; node inventory is not a shader serializer',
        construction_seconds=constructed-before,
        snapshot_seconds=snapshotted-constructed, total_seconds=time.monotonic()-before,
        diagnostics=capture.diagnostics(), native_rendered=False, complete_bank=False)
    (out / 'INSPECTION.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(dict(inspection=str(out / 'INSPECTION.json'),
        construction_seconds=result['construction_seconds'],
        snapshot_seconds=result['snapshot_seconds'],
        vertices=sum(x['vertices'] for x in geometry.values()),
        triangles=sum(x['triangles'] for x in geometry.values()),
        materials=len(materials))), flush=True)


if __name__ == '__main__':
    main()
