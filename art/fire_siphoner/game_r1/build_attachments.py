"""Build a separate muzzle/VFX attachment table from actual render snapshots.

No image edits. The runtime/VFX implementation uses the final displayed private
slot, not the native slot, to look up the socket. No fire stream is implemented.
"""
import argparse, csv, hashlib, json, math, sys, importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'runtime/preview/tools'))
import unit_fire_siphoner_game as unit

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def build(raw, atlas, output, module='fire_siphoner_game'):
    assert module in ('fire_siphoner_game','fire_siphoner_gpu_game')
    unit = importlib.import_module('unit_'+module)
    manifests = {b: json.loads((raw/b/'frames.json').read_text()) for b in unit.BLOCKS}
    source = json.loads((ROOT/'art/fire_siphoner/finish_r1/final_receipt.json').read_text())
    assert sha(unit.BLEND) == source['candidate_sha256']
    module_sha = sha(Path(unit.__file__))
    aim_revision = importlib.import_module('unit_fire_siphoner_gpu_game_r2') if module == 'fire_siphoner_gpu_game' else unit
    table = list(csv.DictReader((atlas/'frames.tsv').open(), delimiter='\t'))
    rows = {(int(r['slot']),r['alt']=='1'):r for r in table}
    assert len(rows) == len(table) == 3496
    attachments = []
    seen = set()
    reused = 0
    for block, m in manifests.items():
        assert m['unit'] == unit.UNIT and m['render']['samples'] == 64
        expected_module = aim_revision if block in ('private_aim_low','private_aim_high') else unit
        expected_module_sha = sha(Path(expected_module.__file__))
        expected = {(p,f,a,slot) for p,f,a,slot in unit.frames(block)}
        actual = set()
        for rec in m['frames']:
            assert rec['source']['sha256'] == source['candidate_sha256']
            assert rec['source']['unit_module'] == Path(expected_module.__file__).name
            assert rec['source']['unit_module_sha256'] == expected_module_sha
            slot = int(rec['slot'].removeprefix(unit.FILE+'-').removesuffix('x'))
            key = (slot,rec['alt'])
            assert key in rows and key not in seen
            seen.add(key)
            actual.add((rec['phase'],rec['facing'],rec['alt'],slot))
            ppu = float(rows[key]['ppu'])
            x,y = rec['siphon_muzzle']['canvas_px_top_left']
            px,py = m['camera']['pivot_px_bottom_left']
            W,H = m['camera']['canvas']
            dx,dy = x-px,H-y-py
            axis = rec['siphon_muzzle']['axis_world']
            assert all(math.isfinite(v) for v in (dx,dy,*axis))
            assert abs(sum(v*v for v in axis)-1) < 1e-5
            assert 0 < x < W and 0 < y < H
            if block == 'aim': phase = rec['phase']
            elif block in ('private_aim_low','private_aim_high'): phase = rec['phase']+1
            else: phase = -1
            attachments.append({'slot':slot,'alt':rec['alt'],'facing':rec['facing'],
                'block':block,'phase':rec['phase'],'source_action':rec['source']['action'],
                'offset_px':[round(dx,6),round(dy,6)],
                'offset_sprite_units':[round(dx/ppu,9),round(dy/ppu,9)],
                'axis_world':axis,'axis_screen':[axis[0],axis[1]*.5+axis[2]*math.sqrt(.75)],
                'held_visible':rec['siphon_muzzle']['held_visible'],
                'aim_held':9 <= phase <= 24,'native_projectile_event':phase == 19})
        assert actual == expected, f'{block}: incomplete or unexpected frames'
    assert seen == set(rows)
    # Exact duplicate hold copies must be actual byte-identical images/masks.
    for block in ('aim','private_aim_low','private_aim_high'):
        m = manifests[block]
        grouped = {}
        for rec in m['frames']:
            p = rec['phase'] + (0 if block == 'aim' else 1)
            if not 9 <= p <= 24: continue
            pair = (sha(raw/block/rec['image']),sha(raw/block/rec['raw_mask']))
            previous = grouped.setdefault(rec['facing'],pair)
            assert pair == previous, f'{block}: held pose reuse is not identical'
            reused += 1
    output.parent.mkdir(parents=True,exist_ok=True)
    doc = {'schema':'byzantine_fire_siphoner_attachments/1',
        'identity':'byzantine:fire_siphoner','gm':196,'separate_effect':True,'fire_baked_into_sprites':False,
        'atlas_manifest_sha256':sha(atlas/'manifest.json'),'model_sha256':source['candidate_sha256'],
        'unit_module_sha256':module_sha,
        'aim_revision_module_sha256':sha(Path(aim_revision.__file__)),
        'socket':'center of FS_R1_Slender_Horn_Nozzle terminal rim, model local +Z',
        'coordinate_notes':'offset_sprite_units relative to sprite pivot, +Y up; use final displayed slot. '
            'Apply renderer transform and sorting independently. Death sockets are inactive. '
            'Native projectile phase 19 is an event reference; VFX graphics/timing/mechanics are separate.',
        'frames':sorted(attachments,key=lambda x:(x['slot'],x['alt']))}
    output.write_text(json.dumps(doc,indent=1)+'\n')
    check={'complete':True,'frames':len(attachments),'banks':len(unit.BLOCKS),
        'held_samples_byte_identical':reused,'separate_effect':True,
        'attachment_sha256':sha(output),'source_model_unchanged':True,
        'no_live_game_check':True}
    (ROOT/'art/fire_siphoner/game_r1/export_checks.json').write_text(json.dumps(check,indent=2)+'\n')
    print(json.dumps(check))

if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--atlas',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--unit',default='fire_siphoner_game')
    a=p.parse_args();build(a.raw,a.atlas,a.out,a.unit)
