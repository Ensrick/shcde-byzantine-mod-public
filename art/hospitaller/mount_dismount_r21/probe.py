"""Locate sampled shield crossings in named anatomy instead of guessing offsets."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shield_pennant_r18'))
import bpy
import common
import fit
from mathutils import Vector

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
for o in bpy.context.scene.objects:
    o.hide_viewport=False
    o.hide_set(False)
bank=json.loads(bpy.context.scene['r12_bank'])
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
shield=bpy.data.objects['R21 transfer | '+bank['shields']['cataphract_kite_no_boss']]
rows=[]
surfaces=[]
for frame in (1,24,40,50):
    bpy.context.scene.frame_set(frame)
    _,_,regions=fit.body_regions(body)
    p,f=fit.evaluated(body)
    pairs=fit.crossings(*fit.evaluated(shield),p,f)
    surfaces.append((p,f))
    counts={name:sum(set(f[j])<=ids for i,j in pairs) for name,ids in regions.items()}
    rows.append(dict(frame=frame,pairs=len(pairs),regions=counts))
out.write_text(json.dumps(rows,indent=2))
print(json.dumps(rows))
if '--scan' in sys.argv:
    board,faces=fit.evaluated(shield)
    scans=[]
    for cm in range(0,41,2):
        moved=[p+Vector((0,-cm/100,0)) for p in board]
        counts=[len(fit.crossings(moved,faces,p,f)) for p,f in surfaces]
        scans.append(dict(forward_m=cm/100,phase_pairs=counts))
        if not any(counts):
            break
    out.with_name(out.stem+'_scan.json').write_text(json.dumps(scans,indent=2))
    print('TRANSLATION_SCAN',json.dumps(scans))
