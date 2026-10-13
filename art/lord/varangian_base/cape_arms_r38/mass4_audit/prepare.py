"""Prepare separate mass4 five-phase proof; no candidate freeze/job until actual completion."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
BASE = OWN.parent / 'pattern_audit/contact_probe_v3/probe.py'
BASE_SHA = '82a747b27ac4a0a3df096e6172b5fe0346ebc92cc289435aa206564c66c5f5fd'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert sha(BASE) == BASE_SHA
text = BASE.read_text()


def once(old, new):
    global text
    assert text.count(old) == 1, (old, text.count(old))
    text = text.replace(old, new)


once("sys.path.insert(0, str(OWN.parent))", "AUDIT_COMMON = OWN.parent / 'pattern_audit'\nsys.path.insert(0, str(AUDIT_COMMON))")
once("OUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/pattern_audit/contact_probe_v3')", "MASS_ROOT = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_mass4_v1')\nOUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/mass4_audit/saved_v1')")
assert text.count('focused.ROOT') == 3
text = text.replace('focused.ROOT', 'MASS_ROOT')
once("    rows = []\n", "    scene_controls = {'Scene.use_gravity': bool(bpy.context.scene.use_gravity),\n                      'render.frame_map_old': int(bpy.context.scene.render.frame_map_old),\n                      'render.frame_map_new': int(bpy.context.scene.render.frame_map_new)}\n    rows = []\n")
once("        row = {'frame': frame, 'actor_source_exact': True, 'shell_mapping_error_m': map_error,", "        row = {'frame': frame, 'actor_source_exact': True, 'scene_controls': scene_controls, 'shell_mapping_error_m': map_error,")
once("              'native_colliders': baked, 'additional_visible_surfaces': sorted(set(visible) - set(baked)),", "              'scene_controls': scene_controls,\n              'native_colliders': baked, 'additional_visible_surfaces': sorted(set(visible) - set(baked)),")
ast.parse(text)
with (OWN / 'probe.py').open('x', encoding='utf-8', newline='\n') as output:
    output.write(text)
receipt = {'status': 'MASS4 FIVE-PHASE PROBE PREPARED ONLY; COMPLETED CANDIDATE FREEZE/AUDIT PENDING',
           'proven_source_probe_sha256': BASE_SHA, 'new_probe_sha256': sha(OWN / 'probe.py'),
           'expected_native_root': 'C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_mass4_v1',
           'scope': 'Same39nonempty native+additional source surfaces; 2originalemptyIDs explicitlyNOTCHECKED; actual2mm bothsheets+rim plus5sampledselfchecks',
           'extra_observations': ['Scene.use_gravity', 'render.frame_map_old', 'render.frame_map_new'],
           'native_jobs': 0, 'native_saves': 0, 'native_solves': 0, 'source_recaptures': 0,
           'limits': 'Preparation only; actual saved topology/actor/contacts/pixels and author verdict pending. Full121/fulltyped not authorized by this preparation.'}
with (OWN / 'PREPARATION.json').open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
