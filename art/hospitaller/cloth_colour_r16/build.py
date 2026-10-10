"""Small absolute red-dye adjustment in a separate saved material-only scene."""
import argparse
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'cloth_colour_r15'))
import build as prior

RED_GAIN = 1.40


def snapshot():
    result = prior.snapshot()
    result['materials'] = {k: v for k, v in result['materials'].items() if not k.startswith('Foot R16 |')}
    return result


def material_hash(mat, omit_gain=False):
    nodes = []
    for node in mat.node_tree.nodes:
        sockets = []
        for side in ('inputs', 'outputs'):
            for socket in getattr(node, side):
                if not hasattr(socket, 'default_value'):
                    continue
                value = socket.default_value
                try:
                    value = list(value)
                except TypeError:
                    pass
                if omit_gain and node.name == 'R15 | selected native dye gain' and side == 'outputs':
                    value = None
                sockets.append((side, socket.identifier, value))
        nodes.append((node.name, node.type, sockets,
            {k: getattr(node, k) for k in ('operation', 'blend_type', 'uv_map', 'attribute_name', 'interpolation', 'extension') if hasattr(node, k)},
            node.image.name if hasattr(node, 'image') and node.image else None))
    return prior.digest(dict(nodes=nodes, links=[(l.from_node.name, l.from_socket.identifier,
        l.to_node.name, l.to_socket.identifier) for l in mat.node_tree.links]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.out.mkdir(parents=True, exist_ok=False)
    old = json.loads(a.source.with_name('material.json').read_text())
    assert prior.sha(a.source) == old['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(a.source), load_ui=False, use_scripts=False)
    before = snapshot()
    assert prior.digest(before) == old['protected_digest']
    print('R15 PROTECTED SOURCE EXACT', flush=True)
    originals = {}
    targets = {}
    for name, target in old['targets'].items():
        source = bpy.data.objects[name].material_slots[target['slot']].material
        assert source.name == target['candidate'] and source.use_fake_user
        assert source.node_tree.nodes['R15 | selected native dye gain'].outputs[0].default_value == 1.25
        originals[source.name] = material_hash(source)
        mat = source.copy()
        mat.name = 'Foot R16 | '+target['role']+' | lighter native red'
        mat.use_fake_user = True
        mat.node_tree.nodes['R15 | selected native dye gain'].outputs[0].default_value = RED_GAIN
        assert material_hash(mat, True) == material_hash(source, True)
        mat['r16_original_material'] = source.name
        bpy.data.objects[name].material_slots[target['slot']].material = mat
        targets[name] = dict(role=target['role'], slot=target['slot'], original=source.name, candidate=mat.name)
    bpy.context.scene['r16_material_scope'] = 'Red dye1.40 absolute; R15 outer balance1.12 unchanged; no motion/texture changes'
    candidate = a.out/'cloth_colour_r16.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False, use_scripts=False)
    assert snapshot() == before
    for name, expected in originals.items():
        assert material_hash(bpy.data.materials[name]) == expected
    for name, target in targets.items():
        mat = bpy.data.objects[name].material_slots[target['slot']].material
        source = bpy.data.materials[target['original']]
        assert mat.name == target['candidate'] and material_hash(mat, True) == material_hash(source, True)
        assert abs(mat.node_tree.nodes['R15 | selected native dye gain'].outputs[0].default_value-RED_GAIN) < 1e-6
    assert not [(o.name, m.name) for o in bpy.data.objects for m in o.modifiers
        if m.type in ('CLOTH', 'COLLISION') and (m.show_render or m.show_viewport)]
    receipt = dict(status='PROPOSED material-only', source=str(a.source), source_sha256=prior.sha(a.source),
        candidate=str(candidate), candidate_sha256=prior.sha(candidate), targets=targets,
        red_gain_before=1.25, red_gain_after=RED_GAIN, outer_gain_unchanged=1.12,
        protected_counts={k: len(v) for k, v in before.items()}, protected_digest=prior.digest(before),
        source_material_hashes=originals, saved_protection_exact=True, only_gain_socket_changed=True,
        original_materials_retained=True, live_physics=0, palette_sha256=old['palette_sha256'])
    (a.out/'material.json').write_text(json.dumps(receipt, indent=2)+'\n')
    bake = json.loads(a.source.with_name('bake.json').read_text())
    bake['candidate'], bake['candidate_sha256'] = str(candidate), receipt['candidate_sha256']
    bake['r16_material_receipt'] = str(a.out/'material.json')
    (a.out/'bake.json').write_text(json.dumps(bake, indent=2)+'\n')
    print('R16 FRESH-OPEN PROTECTION EXACT', receipt['protected_counts'], flush=True)


if __name__ == '__main__':
    main()
