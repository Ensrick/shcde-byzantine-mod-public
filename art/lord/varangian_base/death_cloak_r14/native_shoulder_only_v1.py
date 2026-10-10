"""Keep shoulders/clasp/back seam sewn; let the neck opening respond as cloth.

Controlled hypothesis after rigid neck-tracked support trials fail. Body/action,
rest garment, baseline mass, collider properties and all contact gates retained.
"""
from pathlib import Path
import hashlib,json,numpy as np
base=Path(__file__).with_name('native_single_outward_helmet_v2.py')
base_sha=hashlib.sha256(base.read_bytes()).hexdigest()
def compare_shoulder_only_fixture():
    fixture_root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/shoulder_v1')
    meta=json.loads((fixture_root/'audited_target_fixture.json').read_text())
    assert sha(fixture_root/'audited_target_fixture.npz')==meta['fixture_sha256']
    assert sha(source)==meta['source_sha256']
    data=np.load(fixture_root/'audited_target_fixture.npz')
    wanted=set(range(1491,1524))|set(FRONT_PINS)|set(SHOULDER_PINS)
    assert set(pins)==wanted and len(pins)==43 and not set(pins)&set(COLLAR_SAFE)
    lookup={int(index):i for i,index in enumerate(data['pins'])}
    keys=cloth.data.shape_keys.key_blocks
    actual=np.array([[tuple(keys[f'Neckline target {f:03d}'].data[i].co) for i in pins] for f in range(1,445)],dtype=np.float32)
    rest_actual=np.array([tuple(p.co) for p in keys['Fixed connected fabric rest'].data],dtype=np.float32)
    assert np.array_equal(actual,data['positions'][:,[lookup[i] for i in pins]])
    assert np.array_equal(rest_actual,data['rest']) and np.array_equal(np.array(cloth.matrix_world),data['world_matrix'])
    assert set(actual_pins)==wanted and all(w==1 for w in actual_pins.values())
    receipt=dict(kind='EXACT_AUDITED_TARGET_SUBSET',reference_samples=649,direct_clearance_samples_this_gate=0,
                 pins=43,neck_pins_removed=77,actual_target_keys=444,rest_unchanged=True,pass_targets=True,
                 fixture_sha256=meta['fixture_sha256'],source_sha256=sha(source),
                 scope='Actual43 sewn back seam/clasp/skin-shoulder goals equal the previously649-time audited120-goal subset; no new clearance sweep claimed.77 neck points become free cloth. Full simulated garment and reopened target/contact/preservation checks still required.')
    (out/'shoulder_target_audit.json').write_text(json.dumps(receipt,indent=2));print('## Actual43 audited support subset;77 neck points free',flush=True)
code=base.read_text();marker='lord_outward_code=lord_outward_base.read_text()';assert code.count(marker)==1
edits=[('pins=sorted(set(pins)|set(SHOULDER_PINS));assert len(pins)==120',
        'pins=sorted((set(pins)-set(COLLAR_SAFE))|set(SHOULDER_PINS));assert len(pins)==43'),
       ('compare_fixture_targets()', 'compare_shoulder_only_fixture()')]
code=code.replace(marker,f'lord_outward_edits.extend({edits!r})\n'+marker)
exec(compile(code,str(base),'exec'),globals())
report.update(actual_pin_weight_count=len(actual_pins),support_count=43,neck_supports=0,baseline_adapter_sha256=base_sha,
    scope='Native complete connected cloak;43 unchanged, audited sewn clasp/back seam/skin-shoulder goals.77 former neck goals are free physical cloth. All original body/equipment/actions/garment rest/UV/materials retained; baseline mass and collision properties unchanged. No raw projection/smoothing, wind/noise, contact exclusions, sprites or install. Full saved and visual gates still required.')
(out/'report.json').write_text(json.dumps(report,indent=2))
