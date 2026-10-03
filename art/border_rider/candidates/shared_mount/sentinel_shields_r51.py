"""Use the approved Sentinel shield assembly and pattern inventory on the rider.

Material/rigid equipment review only; no edits to rider anatomy or source scenes.
"""
import sys, json, hashlib
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import straight_jab_r47 as jab
base = jab.base
OUT = base.ART / 'border_rider/review/sentinel_shields_r51'
WORK = OUT / '_work'
SENTINEL = base.ART / 'sentinel'
REGISTRY = SENTINEL / 'shield_patterns_r15/APPROVED_PATTERNS.json'
PREFIX = 'Sentinel_Alt_Round_R8_'
PARTS = [PREFIX + n for n in ('VikingShieldHandle_Circle.003',
    'VikingShieldWood_Circle.000', 'VikingShielRIm_Circle.009')]
RED = (.68, .055, .04)
CENTRE = Vector((0, -.017, -.007363))

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def append_pattern(row):
    source = SENTINEL / row['candidate']
    assert sha(source) == row['candidate_sha256'], source
    with bpy.data.libraries.load(str(source), link=False) as (src, dst):
        names = []
        for stem in PARTS:
            candidates = [n for n in src.objects if n == stem or n.startswith(stem + '.')]
            assert len(candidates) == 1, (row['key'], stem, candidates, src.objects)
            names.append(candidates[0])
        dst.objects = names
    parts = dst.objects
    root = bpy.data.objects.new('BR_Sentinel_Shield_' + row['key'], None)
    bpy.context.scene.collection.objects.link(root)
    materials = set()
    original_meshes = {}
    import team_cloth_r29
    for part in parts:
        bpy.context.scene.collection.objects.link(part)
        original_meshes[part.name] = team_cloth_r29.geometry_digest(part)
        part.parent = root
        part.parent_type = 'OBJECT'
        part.parent_bone = ''
        part.matrix_parent_inverse = Matrix.Identity(4)
        # Source OBJ vertices share XY board / +Z face axes. Discard its import
        # axis conversion, not the coordinates, UVs, weights or surface maps.
        part.matrix_basis = Matrix.Identity(4)
        part.hide_render = False
        part.hide_viewport = False
        for mat in part.data.materials:
            if mat and mat.use_nodes and 'SHCDE_Team_Color' in mat.node_tree.nodes:
                # Copy before tint so an appended dependency cannot dye source mats.
                materials.add(mat)
    copied = {}
    for mat in materials:
        tint = mat.copy()
        tint.node_tree.nodes['SHCDE_Team_Color'].outputs[0].default_value = (*(v * .67 for v in RED), 1)
        copied[mat] = tint
    for part in parts:
        for i, mat in enumerate(part.data.materials):
            if mat in copied:
                part.data.materials[i] = copied[mat]
    rim = parts[2]
    diameter = max(v.co.x for v in rim.data.vertices) - min(v.co.x for v in rim.data.vertices)
    local_fit = Matrix.Scale(.55 / diameter, 4) @ Matrix.Translation(-CENTRE)
    return root, parts, local_fit, original_meshes

def main():
    source = Path(bpy.data.filepath)
    source_hash = sha(source)
    assert source_hash == '57ab1a783d41278846de1b9c5559bd583fa47adc42004ded57e5842b8b870ec7'
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(exist_ok=True)
    scene = bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    import team_cloth_r29, idle_padded_r6
    protected = {o.name: team_cloth_r29.geometry_digest(o) for o in bpy.data.objects if o.type == 'MESH'}
    materials = {m.name: idle_padded_r6.material_signature(m) for m in bpy.data.materials if m.use_nodes and m.node_tree}
    poses = {o.name: [(b.name, list(map(list, b.matrix_basis))) for b in o.pose.bones]
             for o in bpy.data.objects if o.type == 'ARMATURE'}
    old = bpy.data.objects['BR_Chi_Rho_Shield_Arm']
    mount_world = old.matrix_world.copy()
    old.hide_render = True
    old.hide_viewport = True
    bpy.data.objects['BR_Chi_Rho_Shield_Saddle'].hide_render = True
    base.rs.setup_render(base.CFG, 24)
    base.rs.setup_lights(base.CFG, base.CFG['lighting']['preset'])
    scene.render.threads = 2
    cam = base.hc.gk.ensure_camera('BR_Sentinel_Shield_Review_Camera')
    inventory = json.loads(REGISTRY.read_text())['patterns']
    rows = []
    originals = list(bpy.data.objects)
    for row in inventory:
        root, parts, fit, donor_hashes = append_pattern(row)
        root.matrix_world = mount_world @ fit
        base.br.parent_keep(root, old.parent, old.parent_bone)
        bpy.context.view_layer.update()
        normal = mount_world.to_3x3().col[2].normalized()
        toward_camera = (normal + Vector((0, -.20, .15))).normalized()
        base.hc.gk.aim_camera(cam, mount_world.translation + Vector((0, 0, .16)), -toward_camera, 1.70)
        context = OUT / (row['key'] + '_rider.png')
        # The first Chi-Rho views were completed before an inventory-name failure.
        # Reuse only files from this same immutable source/donor/tint review.
        if not context.exists():
            base.hc.gk.render_png(cam, context, (640, 640))
        # Save the actual bone-attached assembly; all seven retain packed donor art.
        candidate = WORK / ('Border_Rider_Sentinel_Shield_' + row['key'] + '_R51.blend')
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
        attached = root.matrix_world.copy()
        parent = root.parent
        parent_type = root.parent_type
        bone = root.parent_bone
        basis = root.matrix_basis.copy()
        inverse = root.matrix_parent_inverse.copy()
        visibility = {o.name: o.hide_render for o in originals}
        for o in originals:
            if o.type == 'MESH': o.hide_render = True
        root.parent = None
        root.matrix_world = base.cs.frame((0, 0, 1), (0, -1, 0), (0, 0, 1)) @ fit
        bpy.context.view_layer.update()
        base.hc.gk.aim_camera(cam, (0, 0, 1), (0, 1, -.06), .67)
        close = OUT / (row['key'] + '_shield.png')
        if not close.exists():
            base.hc.gk.render_png(cam, close, (520, 520))
        for name, hidden in visibility.items(): bpy.data.objects[name].hide_render = hidden
        root.parent = parent
        root.parent_type = parent_type
        root.parent_bone = bone
        root.matrix_parent_inverse = inverse
        root.matrix_basis = basis
        bpy.context.view_layer.update()
        assert (root.matrix_world.translation - attached.translation).length < 1e-6
        for name, digest in donor_hashes.items():
            assert team_cloth_r29.geometry_digest(bpy.data.objects[name]) == digest, name
        rows.append(dict(number=row['number'], key=row['key'], donor=row['candidate'],
            donor_sha256=row['candidate_sha256'], candidate=str(candidate), candidate_sha256=sha(candidate),
            diameter_m=.55, donor_parts=len(parts), donor_geometry_preserved=True))
        for part in parts: bpy.data.objects.remove(part, do_unlink=True)
        bpy.data.objects.remove(root, do_unlink=True)
        print('## R51 Sentinel shield', row['key'], flush=True)
    for name, digest in protected.items():
        assert team_cloth_r29.geometry_digest(bpy.data.objects[name]) == digest, name
    for name, digest in materials.items():
        assert idle_padded_r6.material_signature(bpy.data.materials[name]) == digest, name
    for name, pose in poses.items():
        assert [(b.name, list(map(list, b.matrix_basis))) for b in bpy.data.objects[name].pose.bones] == pose
    assert sha(source) == source_hash
    for row in inventory: assert sha(SENTINEL / row['candidate']) == row['candidate_sha256']
    receipt = dict(source=str(source), source_sha256=source_hash, patterns=rows,
        protected_meshes=len(protected), protected_materials=len(materials), protected_rigs=len(poses),
        source_and_donors_unchanged=True, renderer='Atlas Cycles lights, 24 samples',
        author_review='pending', installed=False,
        scope='Seven approved Sentinel shield assemblies/materials; rigid lowerarm attachment; no anatomy or animation edits.',
        limitations=['Static frame 1 fit only. New rear grip contact and full bow/melee collision sweeps still need review.',
                     'No runtime shuffled pool or sprite export added.'])
    (OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')

if __name__ == '__main__': main()
