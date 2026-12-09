"""Reopen the preview library and verify fit, UV preservation and packed mask inputs."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *

receipt = json.loads((WORK/'render.json').read_text(encoding='utf-8'))
original = WORK/'appearance_library.blend'
assert sha(original)==receipt['library_sha256'] and sha(SOURCE)==SOURCE_HASH
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
shield = bpy.data.objects[SHIELD].data


def surface(mesh):
    uv = mesh.uv_layers.active
    return {tuple((tuple(round(v,7) for v in mesh.vertices[mesh.loops[i].vertex_index].co),
                   tuple(uv.data[i].uv)) for i in polygon.loop_indices)
            for polygon in mesh.polygons}


source_faces = surface(shield)
with bpy.data.libraries.load(str(original),link=False) as (source,loaded):
    loaded.meshes = list(source.meshes)
    loaded.materials = [name for name in source.materials if name.endswith('| neutral')
                        or name=='Varangian matching fire-gilded helmet shell']
meshes = {mesh.name:mesh for mesh in loaded.meshes}
assert set(meshes)=={'Varangian round shield | bossless','Varangian shield paint | annulus',
                     'Varangian shield paint | full face'}
bossless = meshes['Varangian round shield | bossless']
retained = surface(bossless)
assert len(bossless.vertices)==384 and retained <= source_faces
assert all(max((p[0][0]**2+p[0][2]**2)**.5 for p in face)<.13 for face in source_faces-retained)
assert len(retained)<len(source_faces)
materials = {mat.name:mat for mat in loaded.materials}
assert len(materials)==6
for key in PATTERNS:
    material = materials[f'Varangian {key} | neutral']
    mask = material.node_tree.nodes['Sprite_Team_Mask_Varangian_R2']
    assert mask.image.packed_file and mask.image.colorspace_settings.name=='Non-Color'
    color_images = [node.image for node in material.node_tree.nodes
                    if node.type=='TEX_IMAGE' and node != mask]
    assert len(color_images)==2 and all(image.packed_file for image in color_images)
for kind, key in [('annulus','petals'),('full face','chi_rho')]:
    mesh = meshes[f'Varangian shield paint | {kind}']
    mesh.materials[0] = materials[f'Varangian {key} | neutral']
published = WORK/'review_materials.blend'
assert not published.exists()
bpy.data.libraries.write(str(published),set(meshes.values()) | set(materials.values()),
                         fake_user=True,compress=True)
save('verified.json',dict(candidate_library=str(published),candidate_sha256=sha(published),
     retained_board_and_rim_faces=len(retained),removed_boss_faces=len(source_faces-retained),
     original_vertices=851,retained_vertices=384,packed_paint_materials=list(PATTERNS),
     limits='Static review library. The field masks are authored; sprite team-color routing and in-game variant selection are pending.'))
