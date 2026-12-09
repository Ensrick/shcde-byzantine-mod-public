"""One frozen phase, all eight facings. Combine team IDs and layer proof in RGB.

Headless Blender worker for an owned, capped run. All original recipes and
existing raw trees are read-only. Output is diagnostic and cannot be staged.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'r164'
ACTION = 'moving_aim_0'


def replace_once(code, old, new):
    if code.count(old) != 1:
        raise ValueError('Frozen render recipe no longer matches the probe adapter')
    return code.replace(old, new)


def combined_source(source):
    # The team shader input can be a color (including textures). Retain its
    # exact red component, the only component read by the PNG finisher.
    original = "if src:nt.links.new(src,em.inputs['Color'])"
    substitute = """rgb=nt.nodes.new('ShaderNodeCombineColor')
    rgb.mode='RGB'
    if src:
        split=nt.nodes.new('ShaderNodeSeparateColor')
        split.mode='RGB'
        nt.links.new(src,split.inputs['Color']);nt.links.new(split.outputs[0],rgb.inputs[0])
    else:
        rgb.inputs[0].default_value=1. if m.get('team_colour') or m.get('team_color_region') else 0.
    rgb.inputs[1].default_value=1. if who=='upper' else 0.
    rgb.inputs[2].default_value=1. if who=='lower' else 0.
    nt.links.new(rgb.outputs[0],em.inputs['Color'])"""
    old = original + "\n    else:\n        v=1. if m.get('team_colour') or m.get('team_color_region') else 0.\n        em.inputs['Color'].default_value=(v,v,v,1)"
    source = replace_once(source, old, substitute)
    source = replace_once(source, 'def mask_copy(m):', 'def mask_copy(m,who):')
    source = replace_once(source, 'idmat={m:mask_copy(m) for m in materials}',
                          "idmat={(m,who):mask_copy(m,who) for m in materials for who in ('lower','upper')}")
    old = "(holdids[m] if ids else holdmat[m]) if holds and o in lower else idmat[m] if ids else m"
    new = "(holdids[(m,'lower')] if ids else holdmat[m]) if holds and o in lower else idmat[(m,'lower' if o in lower else 'upper')] if ids else m"
    source = replace_once(source, old, new)
    source = replace_once(source, "holdids={m:hold_copy(idmat[m]) for m in materials}",
                          "holdids={key:hold_copy(mat) for key,mat in idmat.items()}")
    source = replace_once(source, "for layer,ids in (('lower',False),('upper',False),('lower',True),('upper',True)):",
                          "for layer,ids in (('lower',True),('upper',True)):")
    source = replace_once(source, "complete=not benchmark and 'proof' not in args", 'complete=False')
    # The probe compares projected anchors and coordinates but needs no new
    # weighty intermediate meshes for its separate semantic verification.
    source = replace_once(source, "np.savez_compressed(out/(key+'.shadow.npz'),points=points.astype('<f4'),triangles=tris.astype('<i4'))",
                          "pass  # no shadow intermediates in the combined ID diagnostic")
    return replace_once(source,
        "out=O/'_work'/('proof' if 'proof' in args else 'batched_benchmark' if benchmark else 'raw')/block;out.mkdir(parents=True,exist_ok=True)",
        "out=DIAGNOSTIC_OUTPUT;out.mkdir(parents=True,exist_ok=False)")


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    path = BASE / 'render.py'
    base = path.read_bytes()
    cooked = combined_source(base.decode().replace('\r\n', '\n'))
    compiled = compile(cooked, str(path), 'exec')
    if args == ['--validate']:
        print('PASS compiled the exact combined material-ID patch without Blender')
        return
    if len(args) != 1:
        raise ValueError('Provide the fresh supervised diagnostic directory')
    output = Path(args[0]).resolve()
    if not output.is_relative_to((HERE / '_work').resolve()) or output.name != 'combined_id':
        raise ValueError('Diagnostic output must be a fresh owned combined_id leaf')
    sys.argv = ['blender', '--', ACTION, 'smoke']
    exec(compiled, {'__file__': str(path), 'DIAGNOSTIC_OUTPUT': output})
    receipt_path = output / 'frames.json'
    receipt = json.loads(receipt_path.read_bytes())
    receipt.update(diagnostic='R171 combined ID, red=team green=upper blue=lower',
                   diagnostic_recipe_sha256=sha256(cooked.encode()).hexdigest(), complete=False)
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
