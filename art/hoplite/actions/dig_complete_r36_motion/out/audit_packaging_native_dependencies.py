"""Read-only packaging metadata: saved native linked images and libraries."""
import hashlib
import json
from pathlib import Path

import bpy

H = Path(__file__).resolve().parent.parent
ROOT = H.parents[3]
OUT = H / 'out/packaging_native_dependencies.json'
assert not OUT.exists(), 'Preserve prior receipt'
scenes = [ROOT / 'art/hoplite/actions/dig_r20/out/key/p14.blend',
          ROOT / 'art/hoplite/actions/dig_elbow_outward_r36/out/initial_elbow_outward.blend',
          H / 'out/initial_both_bind_seed.blend', H / 'out/hoplite_complete_r36_aa.blend']

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def path_info(path):
    path = Path(path).resolve()
    internal = path.is_relative_to(ROOT)
    result = {'path': path.relative_to(ROOT).as_posix() if internal else None,
              'basename': path.name, 'outside_repository': not internal, 'exists': path.is_file()}
    if not internal:
        result['external_path_sha256'] = hashlib.sha256(str(path).encode()).hexdigest()
    if path.is_file():
        result.update(bytes=path.stat().st_size, sha256=sha(path))
    return result

rows = []
for scene in scenes:
    before = sha(scene)
    bpy.ops.wm.open_mainfile(filepath=str(scene))
    used = set()
    for tree in [m.node_tree for m in bpy.data.materials if m.node_tree] + list(bpy.data.node_groups) + [w.node_tree for w in bpy.data.worlds if w.node_tree]:
        for node in tree.nodes:
            image = getattr(node, 'image', None)
            if image is not None:
                used.add(image.name)
    images = []
    for image in bpy.data.images:
        packed = bool(image.packed_file) or bool(image.packed_files)
        row = {'name': image.name, 'source': image.source, 'packed': packed,
               'used_by_material_or_world_node': image.name in used, 'users': image.users}
        if image.filepath and image.source in ('FILE', 'TILED', 'SEQUENCE', 'MOVIE') and not packed:
            row['external_file'] = path_info(bpy.path.abspath(image.filepath, library=image.library))
        images.append(row)
    libraries = [path_info(bpy.path.abspath(library.filepath)) for library in bpy.data.libraries]
    row = {'scene': scene.relative_to(ROOT).as_posix(), 'sha256': before, 'bytes': scene.stat().st_size,
           'images': images, 'libraries': libraries,
           'external_used_image_count': sum(bool(i.get('external_file')) and i['used_by_material_or_world_node'] for i in images),
           'linked_library_count': len(libraries), 'scene_saved': False}
    assert sha(scene) == before, 'Source bytes changed during read-only audit'
    rows.append(row)
result = {'schema': 'r36_packaging_native_dependencies/1', 'scope': 'Read-only saved native metadata; no scene fit, rendering or save. AA is a historical latest-saved diagnostic, not selected final motion.',
          'script': {'path': Path(__file__).resolve().relative_to(ROOT).as_posix(), 'sha256': sha(Path(__file__))},
          'scenes': rows, 'outside_repository_paths_sanitized': True}
OUT.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
print('PACKAGING_NATIVE_DEPENDENCIES', json.dumps([{'scene': r['scene'], 'external_used_images': r['external_used_image_count'], 'libraries': r['linked_library_count']} for r in rows]))
