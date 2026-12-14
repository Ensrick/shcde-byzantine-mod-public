"""Seal the finished bank: catalog.tsv, catalog.sha256 and CLOSED.json for release.py. Run after all 17 actions."""
import hashlib, json
from run import BANK, ROOT

CORE = '826179ba507e59334417179da7214797dd2d8a75'
MOVING = ('mace_walk', 'lance_walk', 'mace_canter', 'lance_canter')


def need(ok, message):
    if not ok:
        raise SystemExit(message)


need(not (BANK / 'CLOSED.json').exists(), 'Already closed')
items = json.loads((ROOT / 'art/cataphract/production/full_variants_20261028/inputs.json')
                   .read_text(encoding='utf-8-sig'))['actions']
lines, total, banks = ['CATV1'], 0, 0
for item in items:
    folder = BANK / item['action']
    receipt = json.loads((folder / 'receipt.json').read_text(encoding='utf-8'))
    canvas = receipt['native_canvas']
    need(not receipt['partial'] and receipt['source'] == item and receipt['phases'] == item['phases']
         and receipt['producer']['producer_commit'] == CORE and len(receipt['banks']) == 80, item['action'] + ' is not complete')
    need(canvas['width'] == (640 if 'death' in item['action'] else 384), item['action'] + ' has an unexpected canvas')
    need(item['action'] not in MOVING or receipt.get('moving_armour_styled') is True,
         item['action'] + ' predates the horse armour fix')
    lines.append('\t'.join(map(str, ['A', item['action'], item['phases'], item['duration'], canvas['width'],
                 canvas['height'], canvas['pivot_px'][0], canvas['height'] - canvas['pivot_px'][1]])))
    for bank in receipt['banks']:
        lines.append('\t'.join(map(str, ['B', item['action'], bank['key'], bank['bytes'], bank['sha256'],
                     bank['index_bytes'], bank['index_sha256']])))
        total += bank['bytes'] + bank['index_bytes']
        banks += 1
raw = ('\n'.join(lines) + '\n').encode()
digest = hashlib.sha256(raw).hexdigest()
(BANK / 'catalog.tsv').write_bytes(raw)
(BANK / 'catalog.sha256').write_bytes((digest + '\n').encode())
(BANK / 'CLOSED.json').write_text(json.dumps(dict(state='CLOSED_NATIVE_BANK_NOT_INSTALLED', producer=CORE,
    actions=len(items), banks=banks, bytes=total, catalog_sha256=digest), indent=1), encoding='utf-8')
print('closed', len(items), 'actions,', banks, 'banks,', round(total / 2**30, 1), 'GiB')
