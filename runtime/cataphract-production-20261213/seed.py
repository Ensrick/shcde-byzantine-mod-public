"""Copy the older renderer's finished frames into the production bank, checked packet by packet."""
import hashlib, json, shutil, struct, time
from run import BANK, ROOT

OLD = ROOT / '_work/cataphract-full-variants-20261028/bank_measured_pilot_1'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def closed(action):
    receipt = json.loads((OLD / action / 'receipt.json').read_text(encoding='utf-8'))
    target = BANK / action
    target.mkdir(parents=True)
    for row in receipt['banks']:
        for name, digest in ((row['file'], row['sha256']), (row['file'] + '.idx', row['index_sha256'])):
            shutil.copyfile(OLD / action / name, target / name)
            assert sha(target / name) == digest, name
    for name in ('recipe.json', 'receipt.json'):
        shutil.copyfile(OLD / action / name, target / name)
    print(action, 'copied complete,', len(receipt['banks']), 'streams')


def partial(action):
    source, target = OLD / action, BANK / action
    old = json.loads((source / 'progress.json').read_text(encoding='utf-8'))
    done, prefixes = old['phases_done'], {}
    target.mkdir(parents=True)
    shutil.copyfile(source / 'recipe.json', target / 'recipe.json')
    tables = sorted(source.glob('*.idx.partial'))
    assert len(tables) == 80
    for table in tables:
        key, end = table.name.removesuffix('.idx.partial'), 0
        raw = table.read_bytes()[:done * 8 * 44]
        assert len(raw) == done * 8 * 44, key
        with (source / (key + '.bin.partial')).open('rb') as data, (target / (key + '.bin.partial')).open('xb') as out:
            for slot in range(done * 8):
                offset, length = struct.unpack_from('<qI', raw, slot * 44)
                packet = data.read(length)
                assert offset == end and hashlib.sha256(packet).digest() == raw[slot * 44 + 12:(slot + 1) * 44], (key, slot)
                out.write(packet)
                end += length
        (target / table.name).write_bytes(raw)
        prefixes[key] = dict(slots=done * 8, data_bytes=end, index_sha256=hashlib.sha256(raw).hexdigest())
    (target / 'progress.json').write_text(json.dumps(dict(
        schema='cat-production-progress/1', action=action, complete=False, phases_done=done,
        phases_total=old['phases_total'], saved_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), prefixes=prefixes,
        segments=[dict(begin=0, end=done, run='bank_measured_pilot_1', source_ref=old['producer_commit'],
                       planner='original', source_verified_after=None)]), indent=1), encoding='utf-8')
    print(action, 'copied', done, 'frames')


if __name__ == '__main__':
    BANK.mkdir(parents=True, exist_ok=True)
    closed('mace_walk')
    partial('lance_walk')
