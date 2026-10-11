"""R50's unchanged complete action renderer, with R3 source-color hooks only."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OLD = ROOT / 'art/hoplite/game_ready_r50'
parser = argparse.ArgumentParser()
parser.add_argument('--plan', type=Path, required=True)
parser.add_argument('--bank', choices=('gold', 'white'), required=True)
parser.add_argument('--kind', choices=('body', 'dig'), required=True)
parser.add_argument('--pattern', required=True)
parser.add_argument('--beard', choices=('clean', 'black'), required=True)
args, extra = parser.parse_known_args(sys.argv[sys.argv.index('--') + 1:])
plan = json.loads(args.plan.read_bytes())
out = Path(plan['output'])


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


cal = module('r4_source_calibration', HERE.parent / 'color_standard_r3/materials.py')
art = cal.art
patches = []


def field_hook(mat):
    changes = [cal.hoplite_neutral(mat)]
    if args.bank == 'white':
        changes.extend(art.apply('Hoplite', args.pattern, [mat]))
    patches.extend(p.receipt() for p in changes)


def change(code, before, after):
    assert code.count(before) == 1, (before, code.count(before))
    return code.replace(before, after)


frozen = json.loads((out / 'hoplite_inputs.json').read_bytes())
frozen['external_out'] = str(out / 'Hoplite' / args.bank)
frozen_path = out / ('hoplite_inputs_' + args.bank + '.json')
if frozen_path.exists():
    assert json.loads(frozen_path.read_bytes()) == frozen
else:
    frozen_path.write_text(json.dumps(frozen, indent=2) + '\n')
path = OLD / ('render_' + args.kind + '.py')
code = path.read_text(encoding='utf-8')
sys.argv = [sys.argv[0], '--', '--pattern', args.pattern, '--beard', args.beard, *extra]
if args.kind == 'body':
    anchor = "source=HERE.parent/'game_ready_r1/render.py';code=source.read_text(encoding='utf-8')"
    inject = anchor + "\ncode=code.replace(\"frozen=read(HERE/'inputs.json')\", \"frozen=read(Path(\"+repr(str(FROZEN_PATH))+\"))\")\ncode=code.replace(\"cfg=read(HERE/'sprite_config.json')\", \"cfg=read(Path(\"+repr(str(CONFIG_PATH))+\"))\")\ncode=code.replace(\"nt.links.new(mix.outputs[0],bsdf.inputs['Base Color']);return result\", \"nt.links.new(mix.outputs[0],bsdf.inputs['Base Color']);FIELD_HOOK(mat);return result\")"
    code = change(code, anchor, inject)
    code = change(code, 'canonical=Path(frozen[\'external_out\'])/\'render/scalloped_star\'/args.beard/\'raw\'/out_dir.name',
                  "canonical=Path(frozen['r50_geometry_root'])/'render/scalloped_star'/args.beard/'raw'/out_dir.name")
else:
    code = change(code, "frozen=json.loads((H/'inputs.json').read_bytes())", 'frozen=json.loads(FROZEN_PATH.read_bytes())')
    code = change(code, "if a.pattern!='chi_rho':", 'if True:')
    code = change(code, "nt.links.new(mix.outputs[0],bsdf.inputs['Base Color']);return result",
                  "nt.links.new(mix.outputs[0],bsdf.inputs['Base Color']);FIELD_HOOK(mat);return result")
scope = {'__file__': str(path), '__name__': '__main__', 'FIELD_HOOK': field_hook,
         'FROZEN_PATH': frozen_path, 'CONFIG_PATH': out / 'hoplite_config.json'}
exec(compile(code, str(path), 'exec'), scope)
folder = Path(frozen['external_out']) / 'render' / args.pattern / args.beard
(folder / ('r4_' + args.kind + '_source_colors.json')).write_text(json.dumps({
    'bank': args.bank, 'kind': args.kind, 'pattern': args.pattern, 'beard': args.beard,
    'source_color_edits': patches,
    'stage': 'Provisional in-game test export; no author acceptance'}, indent=2) + '\n')
