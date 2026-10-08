"""R67: relocate only the old leather wrap; reuse full approved mounted actions."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Vector
ENTRY=Path(__file__).resolve();ROOT=ENTRY.parent;ORIGINAL_NAME=__name__
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
opts=dict(a.split('=',1) for a in args if '=' in a)
STROKE=opts.get('stroke','medium');assert STROKE in ('medium','downward')
source=ROOT.parent/'design_r66/melee.py'
code=source.read_text(encoding='utf-8').split("if __name__=='__main__':")[0]
__file__=str(source);__name__='r67_protected_r66_loader'
exec(compile(code,str(source),'exec'),globals())
__file__=str(ENTRY);__name__=ORIGINAL_NAME
H=ROOT/STROKE;H.mkdir(exist_ok=True)
O=Path('D:/CodexArt/shcde-mameluke-design/design_r67')/STROKE;O.mkdir(parents=True,exist_ok=True)
if STROKE=='downward':
    INV=json.loads((ROOT/'inventory.json').read_text(encoding='utf-8'))
    samples=np.load(ROOT/'donor_samples.npz')
    bone_names=INV['scenes']['donor']['sample_bones'];horse_names=INV['scenes']['donor']['horse_bones']
    for row in INV['scenes'].values():assert sha(row['path'])==row['sha256']
# Complete-action report expects frozen donor data beside its scoped output.
import shutil
sample_source=ROOT/'donor_samples.npz' if STROKE=='downward' else ROOT.parent/'design_r66/donor_samples.npz'
report_sample=H/'donor_samples.npz'
if not report_sample.exists():shutil.copy2(sample_source,report_sample)
assert sha(report_sample)==sha(sample_source), 'Scoped report data differs from frozen donor'

original=np.array([v.co[:] for v in lance.data.vertices])
wrap_indices=sorted({i for p in lance.data.polygons if p.material_index==3 for i in p.vertices})
other=sorted(set(range(len(original)))-set(wrap_indices));assert len(wrap_indices)==32
before=float(original[wrap_indices,2].mean());delta=STATION-before
assert abs(before-.65)<1e-6 and abs(delta-.6833333333333333)<1e-6
for i in wrap_indices:lance.data.vertices[i].co.z+=delta
lance.data.update()
after=np.array([v.co[:] for v in lance.data.vertices]);assert np.array_equal(original[other],after[other])
assert np.max(np.abs((after[wrap_indices]-original[wrap_indices])-np.array([0,0,delta])))<1e-6
center=float(after[wrap_indices,2].mean());assert abs(center-STATION)<1e-6
# Preserve the historical source hash and explicitly permit only the measured wrap translation.
wrap_receipt=dict(source_recipe_sha256=sha(source),source_lance_hash=protected[lance.name],
    vertices=wrap_indices,delta_local_m=delta,before_center_m=before,after_center_m=center,
    fixed_hand_station_m=STATION,baseline_misalignment_m=abs(before-STATION),
    corrected_misalignment_m=abs(center-STATION),other_vertices_exact=True,
    original_materials_preserved=True,source_scene_modified=False,author_review='pending')
protected=dict(protected);protected[lance.name]=ns['c'].mesh_hash(lance)
wrap_receipt['candidate_lance_hash']=protected[lance.name]
(H/'wrap_regression.json').write_text(json.dumps(wrap_receipt,indent=2),encoding='utf-8')
if __name__=='__main__':
    check_all()
    if ns['MODE']!='check':render(ns['MODE'])
