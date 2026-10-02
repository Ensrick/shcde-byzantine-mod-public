"""Correct only the R3 tilt's static horizontal displacement in delivered pivots."""
from pathlib import Path
import csv,json,hashlib,shutil,subprocess,sys,math
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def inventory(root):return {p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
source=ROOT/'runtime/preview/out/units/Hoplite';candidate=HERE/'out/staged/units/Hoplite'
measurement=json.loads((HERE/'out/anchor_measurements.json').read_text())
assert sha(Path(measurement['source']))==measurement['source_sha256'].upper()
assert not candidate.exists(),'Preserve an earlier candidate'
before=inventory(source);shutil.copytree(source,candidate)
tracks=['body_pikeman_ladder']+['variants/'+p.name+'/body_pikeman_ladder' for p in sorted((source/'variants').iterdir())]
assert len(tracks)==15
checks=[];max_error=0
for relative in tracks:
    track=candidate/relative;table=track/'frames.tsv'
    rows=list(csv.DictReader(table.open(),delimiter='\t'));saved=[dict(r) for r in rows]
    assert len(rows)==96
    manifest=json.loads((track/'manifest.json').read_text())
    assert manifest['ladderR3']['angle_from_vertical_deg']==30
    for row,old in zip(rows,saved):
        slot=int(row['slot']);facing=slot%8
        delta=measurement['facings'][facing]['tilt_static_screen_x_px']
        if abs(delta)<1e-5:delta=0
        scale=64/float(row['ppu']);width=int(row['w'])
        if delta:
            row['pivot_x']=f"{float(row['pivot_x'])+delta/(width*scale):.15g}"
        actual=-(float(row['pivot_x'])-float(old['pivot_x']))*width*scale
        error=abs(actual+delta);max_error=max(max_error,error)
        assert error<1e-9
        assert all(row[k]==old[k] for k in row if k!='pivot_x')
        assert math.isfinite(float(row['pivot_x']))
        checks.append({'track':relative,'slot':slot,'facing':facing,'horizontal_shift_px':actual,'error_px':error})
    # A constant per-facing translation leaves all phase/rung displacement intact.
    for f in range(8):
        deltas=[r['horizontal_shift_px'] for r in checks[-96:] if r['facing']==f]
        assert max(deltas)-min(deltas)<1e-9
    with table.open('w',newline='',encoding='utf-8') as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
    manifest['framesSha256']=sha(table)
    manifest['ladderAlignmentR4']={'method':'restore phase-1 pelvis horizontal anchor displaced by the approved whole-rig tilt',
        'static_displacement_m':measurement['static_delta_m'],
        'screen_shift_x_px':[0 if abs(r['correction_screen_x_px'])<1e-5 else r['correction_screen_x_px'] for r in measurement['facings']],
        'vertical_pivots_unchanged':True,'pixels_unchanged':True,'all_cycle_and_native_rung_displacements_unchanged':True,
        'author_live_confirmation_pending':True}
    (track/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
contents={p.relative_to(candidate).as_posix():sha(p).lower() for p in sorted(candidate.rglob('*')) if p.is_file() and p.name!='assets.sha256'}
(candidate/'assets.sha256').write_text(''.join(h+'\t'+p.replace('/','\\')+'\n' for p,h in contents.items()),encoding='utf-8',newline='\n')
after=inventory(candidate);changed=sorted(p for p in before if before[p]!=after[p])
assert set(before)==set(after)
allowed={r+'/'+n for r in tracks for n in ('frames.tsv','manifest.json')}|{'assets.sha256'}
assert set(changed)==allowed and len(changed)==31
assert all(before[p]==after[p] for p in before if p not in allowed)
subprocess.run([sys.executable,str(HERE.parent/'game_ready_r1/check.py'),'--package',str(HERE/'out/staged'),
    '--report',str(HERE/'decoded_checks.json')],check=True)
receipt={'schema':'hoplite_ladder_alignment_r4_export/1','request':'Displaced off to the side by about the width of the ladder',
    'baseline_install_commit':'e956042','author_approved_motion_preserved':True,'measurement':measurement,
    'changed':changed,'before':before,'after':after,'frames_checked':len(checks),
    'max_horizontal_shift_error_px':max_error,'atlas_pages_identical':True,'all_other_row_fields_identical':True,
    'all_phase_and_rung_displacements_preserved':True,'decoded_checks_sha256':sha(HERE/'decoded_checks.json'),
    'status':'Pivot-only integration correction validated; live centering awaits author playtest'}
(HERE/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
(HERE/'out/frame_checks.json').write_text(json.dumps(checks,indent=2)+'\n')
print('CHECKED:',len(checks),'climb frames;',len(changed),'metadata/inventory files;',len(after)-len(changed),'unit files identical; max shift error',max_error)
