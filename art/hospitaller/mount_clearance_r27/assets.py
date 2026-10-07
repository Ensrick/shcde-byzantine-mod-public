"""Narrow saved material and packed-image preservation using the existing scanner."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'reference_workflow' / 'checks'))
import compare_preservation as scanner

p = argparse.ArgumentParser()
p.add_argument('--source', type=Path, required=True)
p.add_argument('--candidate', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()

def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    limitations = []
    materials = {}
    for m in bpy.data.materials:
        value = dict(properties=scanner.rna_payload(m, 'materials/' + m.name, limitations,
            {'node_tree', 'animation_data', 'texture_paint_images', 'texture_paint_slots'}),
            nodes=scanner.node_tree_payload(m.node_tree, limitations))
        materials[m.name] = scanner.digest(value)
    images = {}
    for image in bpy.data.images:
        packed = [hashlib.sha256(bytes(entry.packed_file.data)).hexdigest() for entry in image.packed_files]
        if not packed and image.packed_file:
            packed = [hashlib.sha256(bytes(image.packed_file.data)).hexdigest()]
        if packed:
            images[image.name] = dict(size=list(image.size), colorspace=image.colorspace_settings.name,
                                     alpha_mode=image.alpha_mode, sha256=packed)
        else:
            limitations.append(dict(image=image.name, reason='Unpacked/generated pixels not hashed'))
    return dict(materials=materials, images=images, limitations=limitations)

source, candidate = capture(a.source), capture(a.candidate)
different_materials = [n for n, v in source['materials'].items() if candidate['materials'].get(n) != v]
different_images = [n for n, v in source['images'].items() if candidate['images'].get(n) != v]
a.out.write_text(json.dumps(dict(state='PROPOSED', source_sha256=sha(a.source), candidate_sha256=sha(a.candidate),
    material_count=len(source['materials']), packed_image_count=len(source['images']), different_materials=different_materials,
    different_images=different_images, source_limitations=source['limitations'], candidate_limitations=candidate['limitations'],
    limitations=['Saved shader and packed-image comparison only; does not certify rendered look or geometry']), indent=2))
assert not different_materials and not different_images
print('ASSETS', len(source['materials']), len(source['images']), 'preserved', flush=True)
