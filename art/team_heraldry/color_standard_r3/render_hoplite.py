"""Hoplite's actual motif/atlas route, with its team branch calibrated in 3D."""
import importlib.util
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
argv = sys.argv[sys.argv.index('--') + 1:]
bank, view = argv
OUT = Path('C:/CodexArtReviews/team_color_standard_r3/pilot1/Hoplite/raw/chi_rho') / view / bank
base = Path('C:/CodexArtReviews/hoplite_shield_gold_r52/candidates/chi_rho/hoplite_chi_rho.blend') if bank == 'gold' else Path('C:/CodexArtReviews/yellow_team_heraldry_r1/Hoplite/candidates/chi_rho/hoplite_chi_rho.blend')
inputs = json.loads((ROOT / 'art/hoplite/game_ready_r50/inputs.json').read_text())
config = (ROOT / inputs['patterns']['chi_rho']['scene']).parent / 'sprite_config.candidate.json'
recipe = ROOT / 'art/hoplite/shield_icon_candidate/round2/render_clip.py'
spec = importlib.util.spec_from_file_location('hoplite_source_calibration', HERE / 'materials.py')
cal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cal)
edits = []


def apply_calibration(material):
    before = cal.geometry_digest()
    patch = cal.hoplite_neutral(material)
    assert cal.geometry_digest() == before
    edits.append(patch.receipt())


sys.argv = [str(recipe), '--', '--out', str(OUT), '--base', str(base), '--config', str(config),
            '--source', '../medieval_guard_candidate/round3/rest.json',
            '--action', 'Hoplite_B6_Rest_Relaxed_D3_Phases', '--phases', '22', '--samples', '24']
sys.argv += ['--facings', '3', '--shield-close'] if view == 'close' else ['--facings', *map(str, range(8)), '--zoom', '1']
code = recipe.read_text()
anchor = 'clip.rs.neutralize_team=neutral'
assert code.count(anchor) == 1
code = code.replace(anchor, anchor + '''
uncalibrated_neutral=clip.rs.neutralize_team
def calibrated_neutral(mat,albedo):
 result=uncalibrated_neutral(mat,albedo)
 if mat.name==MATERIAL:apply_calibration(mat)
 return result
clip.rs.neutralize_team=calibrated_neutral
original_setup=clip.rs.setup_render
def gpu_setup(cfg,samples):
 original_setup(cfg,samples)
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for device in prefs.devices:device.use=device.type=='OPTIX'
 assert any(d.use for d in prefs.devices)
 bpy.context.scene.cycles.device='GPU'
clip.rs.setup_render=gpu_setup
''')
exec(compile(code, str(recipe), 'exec'), {'__file__': str(recipe), '__name__': '__main__', 'apply_calibration': apply_calibration})
(OUT / 'calibration.json').write_text(json.dumps({'bank': bank, 'view': view, 'gain': cal.HOPLITE_TEAM_GAIN,
    'source_adapter_sha256': cal.art.hashlib.sha256((HERE / 'materials.py').read_bytes()).hexdigest(),
    'material_after_sha256': cal.art.material_digest(bpy.data.materials['Hoplite_Shield_Downloaded_Gold_Chi_Rho']),
    'edits': edits, 'source_scene': str(base), 'source_scene_sha256': cal.art.hashlib.sha256(base.read_bytes()).hexdigest(),
    'status': 'source candidate, no atlas or game write'}, indent=2) + '\n')
