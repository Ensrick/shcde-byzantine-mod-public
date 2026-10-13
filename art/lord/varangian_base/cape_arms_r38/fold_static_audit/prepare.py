"""New narrow frozen fold candidate audit; proven prior scripts stay unchanged."""
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).parent
REPO = OWN.parents[4]
REFERENCE = OWN.parent/'pattern_audit/static.py'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(REFERENCE) == '229737c1457f8673f25a6b8b311587227e001fe34d93951cb7a722efd0546edf'
text = REFERENCE.read_text()
text = text.replace('pattern_v5_native_v2/Lord_R38_Tailored_Cape_Walk.blend', 'pattern_fold002_v1/Lord_R38_Tailored_Cape_Walk.blend')
text = text.replace('5987786297939fe6318f79a9be88ae485013f03b4082a16a89e875db6f73e62a', 'e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53')
text = text.replace('ece358497e390be1aa0e853eddfc39e7a311cc6d83513c00f83272bcc8a2af44', '2fed90302f7057e29ef13df66e8a87bdac52a679aaffb0cc3478bdf774da0361')
text = text.replace('0d2f93aa5fd34cc1e11b4df3c2ff0f0c56e6b37c6d69a9da133ecc17b1a0fc0c', '6ff963adeccbdd221057876f7689df7e32e8e9877974d55555e260c35cd8167f')
text = text.replace('4bdcae5002b0e130d6a8486df5893a9c0ca4d54caca8cde6b8c498da88a258ea', '9cf3841209426dc788ffff1bc6950eaeb748ca01177b74d2f2758b6891a2bd43')
text = text.replace('< 220', '< 300').replace('Internal220s', 'Internal300s')
needle = "        assert not garment.animation_data and not new_mesh.animation_data"
replacement = needle+'''
        # Precisely identify the one linked new garment before excluding any
        # IDs. All remaining IDs/fields are compared to frozen R34 authority.
        assert new_mesh.name == 'R38 exact tailored cape replay'
        assert len(new_mesh.vertices) == 1413 and len(new_mesh.polygons) == 2629
        assert len(new_key.key_blocks) == 122 and new_key.use_relative
        assert new_key.reference_key.name == 'Basis'
        assert [block.name for block in new_key.key_blocks] == ['Basis'] + [f'Native phase{i}' for i in range(121)]
        assert all(len(block.data) == 1413 for block in new_key.key_blocks)
        assert not new_key.animation_data.nla_tracks and not new_key.animation_data.drivers
        curves = []
        if new_action.is_action_layered:
            for layer in new_action.layers:
                for strip in layer.strips:
                    if hasattr(strip, 'channelbags'):
                        for bag in strip.channelbags: curves.extend(bag.fcurves)
        else:
            curves = list(new_action.fcurves)
        assert len(curves) == 121
        assert {curve.data_path for curve in curves} == {f'key_blocks["Native phase{i}"].value' for i in range(121)}
        assert [modifier.type for modifier in garment.modifiers] == ['TRIANGULATE', 'SOLIDIFY']
        assert len(set(additions.values())) == 4
'''
assert needle in text
text = text.replace(needle, replacement)
text = text.replace("assert np.array_equal(actual[complement], original[complement])",
                    "assert np.array_equal(actual[complement], original[complement])")
text = text.replace("FULL CAPTURED SOURCE ARMV2 STATIC PASS; EXACT4 NEW CLOTH IDS EXCLUDED; AUTHOR PENDING",
                    "FULL CAPTURED FOLD002 SOURCE ARMV2 STATIC PASS; EXACT4 NEW CLOTH IDS EXCLUDED; AUTHOR PENDING")
target = OWN/'audit.py'
assert not target.exists()
target.write_text(text, encoding='utf-8')
candidate = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_fold002_v1/Lord_R38_Tailored_Cape_Walk.blend')
assert sha(candidate) == 'e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53'
inputs = {
    candidate: 'e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53',
    candidate.parent/'build.json': '2fed90302f7057e29ef13df66e8a87bdac52a679aaffb0cc3478bdf774da0361',
    OWN.parent/'build_pattern_fold_trial.py': '6ff963adeccbdd221057876f7689df7e32e8e9877974d55555e260c35cd8167f',
    OWN.parent/'FOLD002_V1_FREEZE.json': '9cf3841209426dc788ffff1bc6950eaeb748ca01177b74d2f2758b6891a2bd43',
    Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/local_plan_v4/PLAN.json'): '1fb1fe540d4639f7529472be01e1424fa49948aeede7b5ee0d3141839e9acfc4',
    Path('D:/CodexArtWork/Lord_Cape_Arms_R38/full_static_audit/saved_v1/STATIC_AUDIT.json'): '38f712d2b93c365e94b601d29d1192ff2d9cc4a12a0e80ca07521c20ca2e6dc1',
}
assert all(sha(path) == value for path, value in inputs.items())
prior_full = OWN.parent/'full_static_audit/FREEZE.json'
full_freeze = json.loads(prior_full.read_text())
for path, value in {**full_freeze['inputs_sha256'], **full_freeze['collectors_sha256']}.items():
    assert sha(Path(path)) == value
inputs.update({Path(path): value for path, value in full_freeze['inputs_sha256'].items()})
manifest = {'status': 'FROZEN BEFORE INDEPENDENT FOLD002 CANDIDATE STATIC AUDIT',
            'scripts_sha256': {name: sha(OWN/name) for name in ['audit.py', 'prepare.py', 'CLAIM.json']},
            'reference_recipe_sha256': sha(REFERENCE), 'prior_full_audit_freeze_sha256': sha(prior_full),
            'inputs_sha256': {str(path): value for path, value in inputs.items()},
            'collectors_sha256': full_freeze['collectors_sha256'],
            'coordinate_exceptions': full_freeze['coordinate_exceptions'],
            'garment_exception': 'Exactly one linked new object/mesh/key/action after1413vertices/2629polygons/Basis+121replay-key and121action-curve validation; no other ID addition/removal allowed',
            'source_original_typed_digest': '95411a882d90e3ab6feba16ea557c0c2fb25d5984e643552b62004a11f1f7a2d',
            'source_supplemental_typed_digest': '9b4a61f82c2b09d136275c06d67e4dfc90f016176852098517fdf893991c9979',
            'native_solves': 0, 'native_saves': 0, 'source_recaptures': 0,
            'threads': 2, 'internal_seconds': 300, 'external_seconds': 600,
            'scope': 'Frozen collector schemas only. Audit-only source coordinate restoration and new garment removal are never saved; final candidate reopened. Motion/contact/cloth/visual/author acceptance remain separate.'}
target = OWN/'FREEZE.json'
assert not target.exists()
target.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
external = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/fold_static_audit')
external.mkdir(parents=True, exist_ok=False)
(external/'FREEZE.json').write_bytes(target.read_bytes())
print(json.dumps({'status': manifest['status'], 'audit_sha256': sha(OWN/'audit.py'), 'freeze_sha256': sha(target)}, indent=2))
