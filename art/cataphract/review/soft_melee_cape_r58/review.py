"""Render an R58 cache on unchanged approved R55b motion, with closer cape views.
Uses the original checked pose/appearance driver without overwriting its outputs.
"""
from pathlib import Path
import hashlib, json

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
SOURCE = REPO / 'art/cataphract/review/mace_swing_r55/melee.py'
OUT = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58')
OUT.mkdir(parents=True, exist_ok=True)
INPUT = OUT.parent / 'mace_swing_r55'
meta = json.loads((INPUT / 'capture_meta.json').read_text())
keys = SOURCE.parent / 'keys.json'
assert hashlib.sha256(keys.read_bytes()).hexdigest() == meta['keys_sha256']
source = SOURCE.read_text(encoding='utf-8')
old = "W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/mace_swing_r55'); W.mkdir(parents=True, exist_ok=True)"
assert source.count(old) == 1
source = source.replace(old, 'W = R58_OUT; W.mkdir(parents=True, exist_ok=True)')
old = "frames = [int(x) for x in OPT['frames'].split('+')]"
assert source.count(old) == 1
source = source.replace(old, "VIEWS.update({'cape_side': ((0, .16, 1.86), (1, 0, -.12), 1.85), 'cape_rear': ((-.18, .1, 1.88), (.6, -.75, -.18), 1.95)})\n" + old)
old = "(H / f'{MODE}_checks.json' if 'checks' not in OPT else H / OPT['checks'])"
assert source.count(old) == 1
source = source.replace(old, "(W / f'{MODE}_checks.json' if 'checks' not in OPT else W / OPT['checks'])")
ns = {'__file__': str(SOURCE), '__name__': '__main__', 'R58_OUT': OUT}
exec(compile(source, str(SOURCE), 'exec'), ns)
checks=ns['checks']
bad=[p for p in checks if p['arm_guard_failures'] or any(v for k,v in p['mace_triangle_pairs'].items() if k!='plume vs helmet beyond root')]
summary={'integer_samples':len(checks),'guard_or_checked_contact_faults':[p['frame'] for p in bad],
         'scope':'Mace vs listed rider/helmet/shield/horse/barding; gloved hands vs helmet; cape vs rendered lamellar. Not every cloth/body contact.',
         'plume':'Protected R55b plume cache; inherited dome resting contacts are recorded separately, not suppressed.'}
(OUT/(ns['OPT'].get('out','frames')+'_summary.json')).write_text(json.dumps(summary,indent=2))
assert not bad,summary
excluded={ns['cloth'].name,'Cataphract_Plume'}
mesh_changes=[name for name,value in ns['meshes'].items() if name not in excluded and ns['c'].mesh_hash(ns['bpy'].data.objects[name])!=value]
assert not mesh_changes,mesh_changes
summary['protected_other_meshes']=len(ns['meshes'])-len(excluded)
summary['protected_other_mesh_changes']=mesh_changes
(OUT/(ns['OPT'].get('out','frames')+'_summary.json')).write_text(json.dumps(summary,indent=2))
if ns['OPT'].get('persist')=='1':
    import sys
    sys.path.insert(0,str(HERE))
    from save_scene import save
    save(ns,OUT/'Cataphract_Soft_Melee_Cape_R58.blend')
