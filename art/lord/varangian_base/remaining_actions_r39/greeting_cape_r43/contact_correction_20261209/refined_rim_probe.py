"""Run the native first-turn probe with three additional cloth samples at the rim."""

import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import helmet_rim_probe
import trial

REFINEMENT_SHA = '8892ab8b827308551541169b96e795d8db054e4e286cad4ca60bd3dc60cb0783'
REFINED_TOPOLOGY_SHA = 'e0f97db1753af8cd7d4b27fde6e362b415654227230d8e06c606bde5cf5cfa3a'
MODE = 'rim_refined_hem_mesh6'


def topology_hash(faces):
    import numpy as np

    value = np.asarray(faces, dtype=np.int64)
    trial.require(value.shape == (2634, 3) and value.min() == 0 and value.max() == 1415,
                  'Unexpected refined topology domain')
    trial.require(np.all(np.diff(np.sort(value, axis=1), axis=1)), 'Degenerate triangle')
    start = np.argmin(value, axis=1)
    value = np.take_along_axis(value, (start[:, None] + np.arange(3)) % 3, axis=1)
    digest = hashlib.sha256(value[np.lexsort((value[:, 2], value[:, 1], value[:, 0]))].tobytes()).hexdigest()
    trial.require(digest == REFINED_TOPOLOGY_SHA, 'Unexpected refined oriented topology')
    return digest


def entry_shell(positions, faces, native):
    import bpy
    import numpy as np

    mesh = bpy.data.meshes.new('Verified temporary refined cloth entry')
    mesh.from_pydata(positions.tolist(), [], faces.tolist())
    mesh.update()
    garment = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(garment)
    fixed = garment.modifiers.new('Exact fixed native triangles', 'TRIANGULATE')
    fixed.quad_method = 'FIXED'
    fixed.ngon_method = 'CLIP'
    fixed.keep_custom_normals = False
    bpy.context.view_layer.update()
    actual, triangles = native.gk.world_mesh(garment)
    trial.require(actual.shape == positions.shape and np.max(np.abs(actual - positions)) < 2e-7
                  and topology_hash(triangles) == topology_hash(faces), 'Refined entry mismatch after Blender evaluation')
    solid = garment.modifiers.new('Exact physical cloth shell', 'SOLIDIFY')
    solid.thickness = .002
    solid.offset = 0.
    bpy.context.view_layer.update()
    return garment


def transform(source):
    # Derive the full five-point entry change without the extra collider.
    import hem_mesh_probe
    from localized_probe import MODES

    MODES[MODE] = (.006, True)
    original_mode = hem_mesh_probe.MODE
    hem_mesh_probe.MODE = MODE
    try:
        text = hem_mesh_probe.transform(source)
    finally:
        hem_mesh_probe.MODE = original_mode
    text = trial.replace_once(text, '        shell = n.placed_shell(positions, faces)',
        '        from rim_refinement import refine\n'
        '        from refined_rim_probe import entry_shell, topology_hash\n'
        '        refined = refine(positions, rest, faces, uv, pins)\n'
        "        positions, rest, faces, uv = (refined[key] for key in ('positions', 'rest_flat', 'faces', 'uv'))\n"
        '        refined_sha = topology_hash(faces)\n'
        '        shell = entry_shell(positions, faces, n)')
    text = trial.replace_once(text, "        layer = mesh.uv_layers.new(name='UVMap')",
        "        layer = mesh.uv_layers.new(name='UVMap')\n"
        "        c.require(len(layer.data) == len(uv) == 7902, 'Refined native UV coverage differs')")
    text = trial.replace_once(text, "            entry_contacts = n.shell_entry_gate(shell, freeze['colliders'])",
        "            entry_contacts = n.shell_entry_gate(shell, freeze['colliders'])\n"
        "            physical_vertices, physical_faces = n.gk.world_mesh(shell)\n"
        "            c.require(physical_vertices.shape == (2832, 3) and physical_faces.shape == (5660, 3),\n"
        "                      'Unexpected native refined 2 mm shell topology')\n"
        "            np.savez_compressed(out / 'REFINED_SHELL_ENTRY.npz', vertices=physical_vertices,\n"
        "                                triangles=physical_faces, midsurface=positions, midsurface_faces=faces)")
    text = trial.replace_once(text, 'vertices.shape == (1413, 3)', 'vertices.shape == (1416, 3)')
    text = trial.replace_once(text, 'c.triangles_sha(triangles) == c.TRI_SHA', 'topology_hash(triangles) == refined_sha')
    text = trial.replace_once(text, 'triangle_hashes.append(c.TRI_SHA)', 'triangle_hashes.append(refined_sha)')
    text = trial.replace_once(text, "archive['positions'].shape == (301, 1413, 3)",
                               "archive['positions'].shape == (301, 1416, 3)")
    text = trial.replace_once(text, "np.array_equal(archive['triangles'], data['triangles'])",
                               "topology_hash(archive['triangles']) == refined_sha")
    return trial.replace_once(text, "                result['entry_resampling'] = redistribution",
        "                result['refined_topology_sha256'] = refined_sha\n"
        "                result['refined_shell_entry_sha256'] = c.sha(out / 'REFINED_SHELL_ENTRY.npz')\n"
        "                result['refined_vertex_parent_faces'] = refined['new_vertex_parent_face'].tolist()\n"
        "                result['refined_vertex_barycentric'] = refined['new_vertex_barycentric'].tolist()\n"
        "                result['entry_resampling'] = redistribution")


def driver():
    # Reuse the audited standalone driver, while substituting only this trial's
    # command, paths, dependency pins, and the geometry transform above.
    trial.require(trial.sha(HERE / 'rim_refinement.py') == REFINEMENT_SHA,
                  'Frozen local collar refinement changed')
    source = (HERE / 'hem_mesh_probe.py').read_text(encoding='utf-8')
    trial.require(trial.sha(HERE / 'hem_mesh_probe.py') == helmet_rim_probe.MESH_PROBE_SHA,
                  'Frozen hem mesh source changed')
    source = source.replace('hem_mesh6_normal', MODE)
    source = source.replace('hem-mesh6-probe', 'refined-rim-probe')
    source = source.replace('cloth_contact7_hem_mesh6_20261209', 'cloth_contact9_refined_rim_20261209')
    source = source.replace('greeting_cape_r43_contact7_hem_mesh6', 'greeting_cape_r43_contact9_refined_rim')
    source = trial.replace_once(source, "'localized_probe.py', 'hem_mesh_probe.py'",
                                "'localized_probe.py', 'hem_mesh_probe.py', 'refined_rim_probe.py', 'rim_refinement.py'")
    source = trial.replace_once(source, "\"'native_worker.py', 'hem_mesh_probe.py'\"",
                                "\"'native_worker.py', 'refined_rim_probe.py'\"")
    source = trial.replace_once(source, '"fast.HERE / \'hem_mesh_probe.py\'"',
                                '"fast.HERE / \'refined_rim_probe.py\'"')
    source = trial.replace_once(source, "'    from hem_mesh_probe import transform'",
                                "'    from refined_rim_probe import transform'")
    scope = dict(__name__='_refined_rim_driver', __file__=str(HERE / 'hem_mesh_probe.py'))
    exec(compile(source, scope['__file__'], 'exec'), scope)
    return scope['wrapper']()


if __name__ == '__main__':
    commands = driver()
    args = sys.argv[1:]
    if args == ['prepare']:
        fast = commands.bind()
        sys.argv = [sys.argv[0], '--stage', 'solve']
        fast.main()
    elif args[:1] == ['transport']:
        commands.transport_main(args[1:])
    else:
        commands.native_main()
