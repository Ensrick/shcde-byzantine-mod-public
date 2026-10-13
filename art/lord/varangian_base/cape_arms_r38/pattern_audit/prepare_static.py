"""New clothed R38 full typed audit; never modify the prior arm-only audit."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
BASE = OWN.parent / 'full_static_audit/audit.py'
BASE_SHA = '22e65bb6716fcba72e8bd566a0a74c750cbf5cf6d2a417320cd5fff43ca3db0a'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(BASE) == BASE_SHA
text = BASE.read_text()


def once(old, new):
    global text
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)


once("CANDIDATE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')", "ARM_SOURCE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')\nARM_SOURCE_SHA = '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'\nCANDIDATE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_v5_native_v2/Lord_R38_Tailored_Cape_Walk.blend')")
once("CANDIDATE_SHA = '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'", "CANDIDATE_SHA = '5987786297939fe6318f79a9be88ae485013f03b4082a16a89e875db6f73e62a'")
once("BUILD_SHA = 'db7cb2c4aad370e26c911d2798288a4e8e55f2761514041c5ef72a83c4409c5e'", "BUILD_SHA = 'ece358497e390be1aa0e853eddfc39e7a311cc6d83513c00f83272bcc8a2af44'")
once("        assert build['source_sha256'] == plan['source_sha256'] == cap.SOURCE_SHA\n        assert Path(build['source']).resolve() == Path(plan['source']).resolve() == cap.SOURCE.resolve()\n        assert build['plan_sha256'] == PLAN_SHA and build['recipe_sha256'] == BUILD_RECIPE_SHA\n        assert build['freeze_sha256'] == BUILD_FREEZE_SHA and set(plan['objects']) == set(ALLOWED)", "        assert build['source_sha256'] == ARM_SOURCE_SHA and Path(build['source']).resolve() == ARM_SOURCE.resolve()\n        assert cap.sha(ARM_SOURCE) == ARM_SOURCE_SHA\n        assert plan['source_sha256'] == cap.SOURCE_SHA and Path(plan['source']).resolve() == cap.SOURCE.resolve()\n        arm_build_path = ARM_SOURCE.parent / 'build.json'\n        assert cap.sha(arm_build_path) == 'db7cb2c4aad370e26c911d2798288a4e8e55f2761514041c5ef72a83c4409c5e'\n        arm_build = json.loads(arm_build_path.read_text())\n        assert arm_build['plan_sha256'] == PLAN_SHA and arm_build['recipe_sha256'] == BUILD_RECIPE_SHA\n        assert arm_build['freeze_sha256'] == BUILD_FREEZE_SHA and set(plan['objects']) == set(ALLOWED)\n        assert build['recipe_sha256'] == '0d2f93aa5fd34cc1e11b4df3c2ff0f0c56e6b37c6d69a9da133ecc17b1a0fc0c'\n        assert build['freeze_sha256'] == '4bdcae5002b0e130d6a8486df5893a9c0ca4d54caca8cde6b8c498da88a258ea'")
once("        assert before_inventory == source_compact['inventory'], 'Original complete ID inventory changed'", '''        expected_inventory = source_compact['inventory']
        assert set(before_inventory) == set(expected_inventory)
        additions = {}
        for kind in before_inventory:
            added = sorted(set(before_inventory[kind]) - set(expected_inventory[kind]))
            removed = sorted(set(expected_inventory[kind]) - set(before_inventory[kind]))
            assert not removed, ('Protected original ID removed', kind, removed)
            if kind in {'objects', 'meshes', 'shape_keys', 'actions'}:
                assert len(added) == 1 and before_inventory[kind] == sorted(expected_inventory[kind] + added)
                additions[kind] = added[0]
            else:
                assert before_inventory[kind] == expected_inventory[kind], ('Undeclared new IDs', kind, added)
        garment, new_mesh, new_key, new_action = [getattr(bpy.data, kind)[additions[kind]] for kind in ('objects', 'meshes', 'shape_keys', 'actions')]
        assert garment.name == 'Lord_R38_Native_Cape_Replay' and garment.type == 'MESH'
        assert garment.data == new_mesh and new_mesh.shape_keys == new_key
        assert new_key.animation_data and new_key.animation_data.action == new_action
        assert not garment.animation_data and not new_mesh.animation_data
        assert all(data.library is None for data in (garment, new_mesh, new_key, new_action))
        original_ids = {data for kind in before_inventory for data in getattr(bpy.data, kind)} - {garment, new_mesh, new_key, new_action}
        users = bpy.data.user_map(subset={new_mesh, new_key, new_action})
        assert not any(user in original_ids for data in (new_mesh, new_key, new_action) for user in users.get(data, set()))
        write(args.out / 'EXPLICIT_NEW_GARMENT_IDS.json', {'names': additions, 'mesh_vertices': len(new_mesh.vertices), 'mesh_polygons': len(new_mesh.polygons),
              'shape_blocks': len(new_key.key_blocks), 'modifiers': [nc.mm.rna(modifier, 'R38/newcape/' + modifier.name) for modifier in garment.modifiers],
              'scope': 'Exactly these4newIDs excluded only in disposable audit memory; focused saved-geometry/replay/contact proof remains separate.'})
        bpy.data.batch_remove(ids={garment, new_mesh, new_key, new_action})
        assert inventory(bpy) == expected_inventory
        result['explicit_new_garment_ids_excluded_in_audit_memory'] = additions''')
once("            assert build['changes'][name]['editable_vertices'] == edited_count", "            assert arm_build['changes'][name]['editable_vertices'] == edited_count")
once("                      source_sha256=cap.SOURCE_SHA, build_sha256=BUILD_SHA, plan=str(PLAN), plan_sha256=PLAN_SHA,", "                      original_R34_sha256=cap.SOURCE_SHA, source_Armv2_sha256=ARM_SOURCE_SHA, build_sha256=BUILD_SHA, plan=str(PLAN), plan_sha256=PLAN_SHA,")
once("        result.update(status='FULL CAPTURED ORIGINAL STATIC PASS WITH EXACT FOUR COORDINATE EXCEPTIONS; AUTHOR PENDING',", "        assert cap.sha(ARM_SOURCE) == ARM_SOURCE_SHA\n        result.update(status='FULL CAPTURED SOURCE ARMV2 STATIC PASS; EXACT4 NEW CLOTH IDS EXCLUDED; AUTHOR PENDING',")
once("                      limits='Exact captured original R34 schemas except four explicitly verified support-coordinate subsets. Audit-only restoration is not output filtering. No arbitrary field/collision/coverage/motion/cape/author or in-game acceptance claim.',", "                      limits='Actual sourceArmv2 coordinates exactly preserved by its certified4-subset plan; every remaining original captured R34 typed field preserved after audit-only4coordinate restore and explicit4newgarment ID removal. No blanket field/collision/coverage/motion/cape/author or game certificate.',")
ast.parse(text)
with (OWN / 'static.py').open('x', encoding='utf-8', newline='\n') as output:
    output.write(text)
print(json.dumps({'status': 'NEW R38 CLOTH STATIC DRIVER PREPARED', 'base_sha256': BASE_SHA, 'driver_sha256': sha(OWN / 'static.py')}, indent=2))
