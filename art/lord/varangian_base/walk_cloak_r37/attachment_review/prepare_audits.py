"""Prepare new R37 read-only audit drivers; never launch Blender or alter R36."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
PRIOR = REPO / 'art/lord/varangian_base/walk_cloak_r36/attachment_review'
SHA = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
SOURCE_FILES = {
    'audit_focused_bilinear_fixed.py': '88c2edc8b7dc1c88ffb3c3697ca6aa1307519c7f92397632ef9b6a623633f701',
    'audit_original_static.py': 'de8877642429c73635726a636f5e4366ba9a0e8d7772842855acb1e5abb4f787',
}


def replace_once(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def write_new(name, text):
    ast.parse(text)
    with (OWN / name).open('x', encoding='utf-8', newline='\n') as output:
        output.write(text)


for name, expected in SOURCE_FILES.items():
    assert SHA(PRIOR / name) == expected, ('Frozen R36 driver changed', name)

common_old = "OLD = REPO / 'art/lord/varangian_base/walk_cloak_r35/audit_review'\nsys.path[:0] = [str(OWN), str(OLD)]"
common_new = "PRIOR = REPO / 'art/lord/varangian_base/walk_cloak_r36/attachment_review'\nOLD = REPO / 'art/lord/varangian_base/walk_cloak_r35/audit_review'\nsys.path[:0] = [str(OWN), str(PRIOR), str(OLD)]"
candidate_arg = "    parser.add_argument('--candidate-path', type=Path, default=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/damped_v1/Lord_R37_Cloaked_Walk.blend'))\n    parser.add_argument('--build-sha', required=True)\n"

text = (PRIOR / 'audit_focused_bilinear_fixed.py').read_text()
text = replace_once(text, common_old, common_new)
text = replace_once(text, 'Focused actual saved FIXED bilinear60x73 R36 motion/replay/shell gate; full static audit OPEN.', 'Focused saved R37 damped cape: original motion, exact replay and actual shell gate.')
text = replace_once(text, 'actual source capture from the capped prior audit is recipe authority only.', 'original persisted R34 authorities are reused without source recapture.\nFull original static comparison is a separate driver, not inferred here.')
text = text.replace("'## R36 audit", "'## R37 audit")
text = replace_once(text, "'full_static_preservation': 'OPEN: broad candidate capture incomplete at prior600s cap'", "'full_static_preservation': 'SEPARATE AUDIT REQUIRED: frozen original R34 authorities reused'")
text = replace_once(text, "    parser.add_argument('--candidate-sha', required=True)\n", "    parser.add_argument('--candidate-sha', required=True)\n" + candidate_arg + "    parser.add_argument('--setup-sha', required=True)\n    parser.add_argument('--samples-sha', required=True)\n")
text = replace_once(text, "        assert cap.sha(OWN / 'contact_gate_bilinear.py') == DENSE_GATE_SHA", "        assert Path(cg.__file__).resolve() == (PRIOR / 'contact_gate_bilinear.py').resolve()\n        assert cap.sha(PRIOR / 'contact_gate_bilinear.py') == DENSE_GATE_SHA")
text = replace_once(text, "        assert Path(fixed.__file__).resolve() == (OWN/'fixed_triangle_connectivity.py').resolve()", "        assert Path(fixed.__file__).resolve() == (PRIOR/'fixed_triangle_connectivity.py').resolve()")
text = replace_once(text, "        assert cap.sha(OWN/'fixed_triangle_connectivity.py') == FIXED_CONNECTIVITY_SHA", "        assert cap.sha(PRIOR/'fixed_triangle_connectivity.py') == FIXED_CONNECTIVITY_SHA")
text = replace_once(text, "        build = json.loads((root / 'build.json').read_text())", "        assert candidate.resolve() == args.candidate_path.resolve(), 'Unexpected candidate path'\n        assert cap.sha(root / 'build.json') == args.build_sha, 'Frozen build receipt changed'\n        build = json.loads((root / 'build.json').read_text())")
text = replace_once(text, "        assert cap.sha(root / 'native_samples.npz') == build['native_samples_sha256']", "        assert cap.sha(root / 'native_samples.npz') == build['native_samples_sha256'] == args.samples_sha")
text = replace_once(text, "        setup = json.loads((native_root / 'setup.json').read_text())", "        assert cap.sha(native_root / 'setup.json') == args.setup_sha, 'Frozen setup receipt changed'\n        setup = json.loads((native_root / 'setup.json').read_text())") if text.count("        setup = json.loads((native_root / 'setup.json').read_text())") == 1 else text.replace("        setup = json.loads((native_root / 'setup.json').read_text())", "        assert cap.sha(native_root / 'setup.json') == args.setup_sha, 'Frozen setup receipt changed'\n        setup = json.loads((native_root / 'setup.json').read_text())")
text = replace_once(text, "        cape = bpy.data.objects[build['replay_object']]", "        assert build['replay_object'] == 'Lord_R37_Native_Cape_Replay', 'Wrong new garment object'\n        cape = bpy.data.objects[build['replay_object']]")
text = replace_once(text, "        authority = json.loads(authority_file.read_text())", "        assert cap.sha(authority_file) == '6524b1074c9106693813469186f6a77a31f3384e791323400a704b8cea805161', 'Frozen original actor authority changed'\n        authority = json.loads(authority_file.read_text())")
text = replace_once(text, "        assert triangulate.name == 'R36 fixed native fabric diagonals'", "        assert triangulate.name == 'R37 fixed native fabric diagonals'")
text = replace_once(text, "nc.mm.rna(triangulate, 'R36/Triangulate')", "nc.mm.rna(triangulate, 'R37/Triangulate')")
text = replace_once(text, "nc.mm.rna(solid, 'R36/Solidify')", "nc.mm.rna(solid, 'R37/Solidify')")
text = replace_once(text, "        assert cap.sha(candidate) == expected_candidate_sha and cap.sha(cap.SOURCE) == cap.SOURCE_SHA", "        assert cap.sha(candidate) == expected_candidate_sha and cap.sha(cap.SOURCE) == cap.SOURCE_SHA\n        assert cap.sha(root / 'build.json') == args.build_sha and cap.sha(root / 'native_samples.npz') == args.samples_sha\n        assert cap.sha(native_root / 'setup.json') == args.setup_sha")
write_new('audit_focused_damped.py', text)

text = (PRIOR / 'audit_original_static.py').read_text()
text = replace_once(text, common_old, common_new)
text = replace_once(text, "    parser.add_argument('--candidate-sha', required=True)\n", "    parser.add_argument('--candidate-sha', required=True)\n" + candidate_arg)
text = replace_once(text, "        assert cap.sha(OWN / 'audit_saved.py') == PRIOR_SHA", "        assert Path(prior.__file__).resolve() == (PRIOR / 'audit_saved.py').resolve()\n        assert cap.sha(PRIOR / 'audit_saved.py') == PRIOR_SHA")
text = replace_once(text, "        build = json.loads(build_path.read_text())", "        assert candidate.resolve() == args.candidate_path.resolve(), 'Unexpected candidate path'\n        assert cap.sha(build_path) == args.build_sha, 'Frozen build receipt changed'\n        build = json.loads(build_path.read_text())\n        assert build['replay_object'] == 'Lord_R37_Native_Cape_Replay', 'Wrong new garment object'")
text = replace_once(text, "        if args.focused_receipt:\n            result['focused_receipt']", "        if args.focused_receipt:\n            focused = json.loads(args.focused_receipt.read_text())\n            assert focused['candidate_sha256'] == args.candidate_sha and focused['build_sha256'] == args.build_sha, 'Focused receipt is from a different candidate'\n            result['focused_receipt']")
text = replace_once(text, "        assert cap.sha(candidate) == args.candidate_sha and cap.sha(cap.SOURCE) == cap.SOURCE_SHA", "        assert cap.sha(candidate) == args.candidate_sha and cap.sha(cap.SOURCE) == cap.SOURCE_SHA\n        assert cap.sha(build_path) == args.build_sha, 'Build receipt changed during static audit'")
write_new('audit_original_static.py', text)

receipt = {'status': 'DRIVERS PREPARED ONLY; NO BLENDER RUN OR CANDIDATE FREEZE',
           'original_drivers': SOURCE_FILES,
           'new_drivers': {name: SHA(OWN / name) for name in ('audit_focused_damped.py', 'audit_original_static.py')},
           'source_authorities': 'Original R34 actor/static authority in R36 external banks, never recaptured',
           'unchanged_helpers': 'Pinned R36 contact/fixed/compact collectors and R35 native preservation helpers',
           'native_runs': 0, 'saves': 0,
           'limits': 'Preparation is not candidate verification, naturalness, self/continuous collision, loop closure or author acceptance.'}
with (OWN / 'PREPARATION.json').open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
