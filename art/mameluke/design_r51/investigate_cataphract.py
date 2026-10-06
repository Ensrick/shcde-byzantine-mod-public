"""R51c investigation, Cataphract side (READ-ONLY on the Cataphract unit).

Loads the approved R53 canter exactly as canter_current_r53/capture.py does (driver.load(): R43 scene, R49 driver,
registered canter, trunk-only barding skin) and records per canter phase (measure_common.record): rider pelvis, foot
and ball bone heads, the greave+boot mesh, the R6 tack (straps/stirrups) mesh, every horse bone head and the Torso2
frame. Nothing is written into the main repository or the Cataphract's scratch folder. Output:
D:/CodexArt/shcde-mameluke-design/design_r51/investigate/cataphract_canter.npz (+ _names.json)
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script <this> -Tag claude_mameluke_r51_inv_cat -TimeoutSec 1800
"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CAT_H = Path(r'C:\Users\danjo\source\repos\shcde-byzantine-mod\art\cataphract\review\canter_current_r53')
OUT = Path('D:/CodexArt/shcde-mameluke-design/design_r51/investigate'); OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(CAT_H)); sys.path.append(str(HERE))   # HERE last: never shadow Cataphract modules
import bpy
import numpy as np
import driver
import measure_common as mc
d = driver.load()
rig, horse = d['rig'], d['horse']
data, names = mc.record(d['apply'], range(32), rig, horse, bpy.data.objects['Cataphract_R6_Original_Straps_Stirrups'],
                        bpy.data.objects['Cataphract_Varangian_Bracers_Greaves_Boots_R2'])
np.savez_compressed(OUT / 'cataphract_canter.npz', **data)
(OUT / 'cataphract_canter_names.json').write_text(json.dumps({'horse_bones': names, 'gait': 'Kenchoo_Proof_Canter_Registered',
    'source': 'canter_current_r53 driver.load() (read only)', 'tack_parent': bpy.data.objects['Cataphract_R6_Original_Straps_Stirrups'].parent.name,
    'tack_modifiers': [(m.type, getattr(m, 'object', None) and m.object.name) for m in bpy.data.objects['Cataphract_R6_Original_Straps_Stirrups'].modifiers]}))
print('## cataphract investigation saved', {k: v.shape for k, v in data.items()}, flush=True)
