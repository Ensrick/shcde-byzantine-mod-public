"""Correct two demonstrated rational-cycle boundary samples on a separate cache."""
from pathlib import Path
import json,hashlib,numpy as np
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112')
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
records=json.loads((H/'capture_receipt.json').read_text());z=records['riding_forward'];assert sha(z['cache'])==z['sha256']
with np.load(z['cache']) as bank:d={k:bank[k] for k in bank.files}
names=z['gear'];parts=['R50_Physics_Cataphract_R7_Hind_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor_Simulated_Leather_Edges','Mameluke_R52_Surface_Anchored_Tail_Trim'];keys=['gear_'+str(names.index(n)) for n in parts]
before={k:v.copy() for k,v in d.items()};changes=[]
for phase in [0,24,48,72,96,120]:
    i=z['indices'].index(phase);canonical=(phase%24)*4/3;legacy=((phase/30)%.8)*40
    assert canonical==0 and np.array_equal(d['horse_basis'][i],d['horse_basis'][0]) and np.array_equal(d['gear_0'][i],d['gear_0'][0])
    for name,key in zip(parts,keys):
        diff=float(np.abs(d[key][i]-d[key][0]).max())
        if diff>2e-5:
            assert phase in [72,120] and legacy>31.99999
            d[key][i]=d[key][0];changes.append({'source_index':phase,'source_seconds':phase/30,'part':name,'legacy_cloth_phase':legacy,'canonical_cloth_phase':canonical,'max_original_error_m':diff})
assert len(changes)==6
for key,value in d.items():
    if key not in keys:assert np.array_equal(value,before[key]),key
    else:
        for i,phase in enumerate(z['indices']):
            if phase not in [72,120]:assert np.array_equal(value[i],before[key][i]),(key,phase)
out=O/'riding_forward_canonical_boundary_source.npz';assert not out.exists();np.savez_compressed(out,**d)
fixed=json.loads(json.dumps(records));fixed['riding_forward'].update(cache=str(out),sha256=sha(out),source_cache=z['cache'],source_cache_sha256=z['sha256'],boundary_correction='Exact source30fps integer phases72/120 correspond to five/three complete0.8s cycles. Legacy float modulo sampled31.999999999999993 rather than0 on three rear cloth surfaces. Reuse their actual phase0 vertices; source arm/body/fingers/shot and all other data are byte-identical.')
(H/'capture_boundary_receipt.json').write_text(json.dumps(fixed,indent=2)+'\n')
(H/'boundary_correction.json').write_text(json.dumps({'source':z,'candidate':fixed['riding_forward'],'changes':changes,'unmodified_other_arrays':len(d)-3,'only_modified_gear_arrays':keys,'all_other_rows_bit_identical':True,'source_curves_and_original_files_unchanged':True,'scope':'Discrete source-clock boundary correction only. Not a cloth re-simulation, removal of source gait seam, independent-clock or continuous-contact validation.'},indent=2)+'\n')
print(json.dumps({'corrected_samples':len(changes),'cache':str(out),'sha256':sha(out)}))
