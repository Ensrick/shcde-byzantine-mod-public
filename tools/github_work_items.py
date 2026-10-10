"""Publish the validated delivery board as GitHub issues through authenticated gh.

Planning is read-only on GitHub. Publishing requires an explicit --publish.
Stable markers recover interrupted creates; readback verifies every managed body.
Only generated sections are edited, and concurrent remote edits cause refusal.
No unit acceptance, issue closure, release, account settings or game changes.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from project_work_items import ROOT, load_and_check, parent_state

REPO = 'Ensrick/shcde-byzantine-mod-builds'
RECEIPT = ROOT / 'PROJECT_GITHUB_PUBLICATION.json'
MARKER = re.compile(r'^<!-- byzantine-work-item: ([A-Z0-9-]+) -->$', re.M)


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def normalized(text):
    return text.replace('\r\n', '\n').replace('\r', '\n')


def digest(value):
    return hashlib.sha256(value.encode('utf-8') if isinstance(value, str) else value).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def gh(*args, parse=True):
    executable = shutil.which('gh')
    if not executable:
        raise RuntimeError('gh is unavailable; install/authenticate it outside this publisher.')
    result = subprocess.run([executable, *args], capture_output=True, text=True,
                            encoding='utf-8', timeout=60)
    if result.returncode:
        raise RuntimeError(f'gh {args[0]} failed ({result.returncode}): {result.stderr.strip()}')
    return json.loads(result.stdout) if parse else result.stdout.strip()


def issues():
    rows = gh('issue', 'list', '--repo', REPO, '--state', 'all', '--limit', '1000',
              '--json', 'number,title,body,state,url')
    if len(rows) >= 1000:
        raise RuntimeError('Issue inventory hit its limit; refuse incomplete duplicate discovery.')
    found = {}
    for row in rows:
        for key in MARKER.findall(normalized(row['body'])):
            if key in found:
                raise RuntimeError(f'Duplicate marker {key}; reconcile before publishing.')
            found[key] = row
    return found


def read_issue(number):
    return gh('issue', 'view', str(number), '--repo', REPO,
              '--json', 'number,title,body,state,url')


def bounds(body, key):
    body = normalized(body)
    start = f'<!-- byzantine-work-item: {key} -->'
    end = f'<!-- byzantine-work-item:end {key} -->'
    if body.count(start) != 1 or body.count(end) != 1:
        raise RuntimeError(f'{key}: managed boundaries missing/ambiguous; refuse to overwrite.')
    left, right = body.index(start), body.index(end) + len(end)
    if right <= left:
        raise RuntimeError(f'{key}: reversed managed boundaries.')
    return body, left, right


def managed(body, key):
    body, left, right = bounds(body, key)
    return body[left:right]


def merge(body, key, new):
    body, left, right = bounds(body, key)
    return body[:left] + new + body[right:]


def wrap(key, lines):
    body = '\n'.join([f'<!-- byzantine-work-item: {key} -->', *lines,
                      f'<!-- byzantine-work-item:end {key} -->'])
    if re.search(r'(?<![A-Za-z0-9])[A-Za-z]:[\\/]|/(?:Users|home)/', body):
        raise RuntimeError(f'{key}: personal/absolute path in public body.')
    if len(body.encode('utf-8')) > 60000:
        raise RuntimeError(f'{key}: body exceeds bounded publication size.')
    return body


def link(key, refs):
    return f'[{key}]({refs[key]["url"]})' if key in refs else f'`{key}`'


def definitions(data):
    return [('PROJECT', '[Project] Byzantine expansion scope and completion'),
            ('E-03', 'Troop placement menu spear icon has a mismatched outline and red selection dot'),
            *[(p['id'], f'[{p["id"]}] {p["title"]}') for p in data['deliverables']]]


def bodies(data, refs):
    by_parent = {p['id']: p for p in data['deliverables']}
    parent_for = {i['id']: p['id'] for p in data['deliverables'] for i in p['items']}
    core = [p for p in data['deliverables'] if p['scope'] == 'core']
    count = sum(len(p['items']) for p in data['deliverables'])
    index = ['## Project scope and completion', '',
             f'Snapshot reviewed {data["reviewed"]}: {len(by_parent)} parent deliverables, '
             f'{count} child work items, {len(core)} core parents. '
             f'{sum(parent_state(p) == "accepted" for p in core)} core parents fully accepted.', '',
             data['description'], '', '**Completion rule:** ' + data['completion_rule'], '',
             'Existing approved parts are credited inside their parent. Source approval, export, '
             'installation and acceptance of the current game version are distinct states. '
             'An open parent retains its accepted children. Later/separate scope is visible '
             'without silently adding it to the eight-unit roster.', '',
             'The eight recruits are Hoplite, Sentinel, Vanguard, Border Rider, Cataphract, '
             'Varangian, Icon Bearer and Fire Siphoner. The custom Lord is an additional subject.', '',
             '| Deliverable | Scope | Whole state |', '|---|---|---|']
    for p in data['deliverables']:
        index.append(f'| {link(p["id"], refs)} — {p["title"]} | {p["scope"]} | {parent_state(p)} |')
    index += ['', '## Current reports and publication', '',
              '- [Publication incident: priority one](https://github.com/' + REPO + '/issues/4). '
              'Authenticated CLI writes are verified; the connector returned 403.',
              '- ' + link('E-03', refs) + ': spear icon outline and selected red dot.',
              '- [Existing #1](https://github.com/' + REPO + '/issues/1): Varangian bare-face appearance request.',
              '- [Existing #2](https://github.com/' + REPO + '/issues/2): donor placement ghost.',
              '- [Existing #3](https://github.com/' + REPO + '/issues/3): editor recruitment speech.', '',
              'This is a mirror of `PROJECT_WORK_ITEMS.json` and its generated `ISSUES.md` '
              'delivery section. Evidence paths in the parent issues refer to the local source '
              'and companion repositories; they are not files hosted in this builds-only repository. '
              'The detailed lettered defect ledgers remain with those repositories. '
              'No game fix or tester release is implied by publishing these work items.']
    result = {'PROJECT': wrap('PROJECT', index)}
    editor_icon = next(i for i in by_parent['S-EDITOR']['items'] if i['id'] == 'S-EDITOR-01')
    icon_state = editor_icon['status']
    icon_checked = 'x' if icon_state in ('accepted', 'moot') else ' '
    result['E-03'] = wrap('E-03', [
        '## Author report — 2026-10-07', '',
        'In the troop placement menu, the Byzantine spear icon lacks an outline matching '
        'the neighboring native menu icons. A red dot appears on it when selected.', '',
        '## Reproduction', '',
        '1. Open the Map Editor troop placement menu.',
        '2. Compare the Byzantine spear icon with adjacent native icons.',
        '3. Select the Byzantine icon and inspect its selected state.', '',
        '## Acceptance', '',
        f'- [{icon_checked}] Outline matches native icons in style, color and thickness.',
        f'- [{icon_checked}] Selected appearance follows the native menu without a stray red dot.',
        f'- [{icon_checked}] Normal, hovered and selected states are consistent and readable.', '',
        f'**Local work-item state: {icon_state}.** {editor_icon["evidence"]}', '',
        f'Local defect `E-03`, related to `E-01`; delivery parent {link("S-EDITOR", refs)} '
        f'and scope index {link("PROJECT", refs)}.'
    ])
    for p in data['deliverables']:
        lines = [f'## {p["title"]}', '',
                 f'**Scope:** {p["scope"]}. **Whole-deliverable state:** {parent_state(p)}.', '',
                 '**Completed/current parts:** ' + p['current_parts'], '',
                 '**Remaining work:** ' + p['remaining'], '',
                 '**Owner:** ' + p['owner'], '',
                 '## Child work items', '',
                 'Checked means accepted or explicitly moot. Source approvals and installation '
                 'credit remain in the evidence; other states remain unchecked.']
        for item in p['items']:
            checked = 'x' if item['status'] in ('accepted', 'moot') else ' '
            required = 'required' if item.get('required', True) else 'optional/deferred'
            lines += ['', f'- [{checked}] **{item["id"]} — {item["title"]}** '
                      f'({item["status"]}; {required})',
                      '  - Evidence/current result: ' + item['evidence'],
                      '  - Acceptance/remaining deliverable: ' + item['acceptance']]
            if item.get('author_acceptance'):
                lines.append('  - Author acceptance: ' + item['author_acceptance'])
            if item.get('depends_on'):
                deps = []
                for dep in item['depends_on']:
                    parent = dep if dep in by_parent else parent_for[dep]
                    deps.append(link(parent, refs) + (f' / `{dep}`' if parent != dep else ''))
                lines.append('  - Depends on: ' + ', '.join(deps) + '.')
            if item['id'] == 'S-EDITOR-01':
                lines.append('  - Published defect: ' + link('E-03', refs) + '.')
        lines += ['', '## Evidence locations and completion', '',
                  *['- `' + source + '`' for source in p['sources']], '',
                  data['completion_rule'], '',
                  'Evidence paths refer to the local source/companion repositories. '
                  'This public builds repository does not host those source files.', '',
                  'Project scope/completion index: ' + link('PROJECT', refs) + '.']
        result[p['id']] = wrap(p['id'], lines)
    return result


def plan(directory):
    if directory.exists():
        raise RuntimeError('Plan directory already exists; use it or choose a new directory.')
    raw = (ROOT / 'PROJECT_WORK_ITEMS.json').read_bytes()
    data = load_and_check()
    if data != json.loads(raw) or raw != (ROOT / 'PROJECT_WORK_ITEMS.json').read_bytes():
        raise RuntimeError('Board changed during validation; retry planning.')
    remote = issues()
    previous = json.loads(RECEIPT.read_text(encoding='utf-8')) if RECEIPT.exists() else {}
    old = {r['id']: r for r in previous.get('issues', [])}
    targets = []
    for key, title in definitions(data):
        row = remote.get(key)
        managed_hash = digest(managed(row['body'], key)) if row else None
        if key in old:
            if (not row or row['number'] != old[key]['number']
                    or managed_hash != old[key]['managed_sha256'] or row['title'] != old[key]['title']):
                raise RuntimeError(f'{key}: remote managed content changed since receipt; reconcile first.')
        targets.append({'id': key, 'title': title, 'number': row['number'] if row else None,
                        'old_title': row['title'] if row else None,
                        'expected_managed_sha256': managed_hash})
    refs = {key: row for key, row in remote.items()}
    preview = bodies(data, refs)
    directory.mkdir(parents=True)
    (directory / 'source.json').write_bytes(raw)
    document = {'schema': 'byzantine_github_plan/1', 'repo': REPO, 'planned_at_utc': stamp(),
                'source_sha256': digest(raw), 'source_base_commit': subprocess.check_output(
                    ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'targets': targets}
    write_json(directory / 'plan.json', document)
    for key, body in preview.items():
        (directory / f'{key}.md').write_text(body + '\n', encoding='utf-8')
    print(json.dumps({'mode': 'read-only plan', 'issues': len(targets),
                      'creates': sum(t['number'] is None for t in targets),
                      'source_sha256': document['source_sha256']}), flush=True)


def read_plan(directory):
    document = json.loads((directory / 'plan.json').read_text(encoding='utf-8'))
    raw = (directory / 'source.json').read_bytes()
    if document['repo'] != REPO or digest(raw) != document['source_sha256']:
        raise RuntimeError('Plan repository/snapshot integrity failed.')
    data = json.loads(raw)
    if [(t['id'], t['title']) for t in document['targets']] != definitions(data):
        raise RuntimeError('Plan target identity/title differs from frozen source.')
    return document, data


def publish(directory):
    document, data = read_plan(directory)
    checkpoint = directory / 'progress.json'
    progress = json.loads(checkpoint.read_text(encoding='utf-8')) if checkpoint.exists() else {}
    refs = issues()
    expected = {}
    # Preflight all existing managed sections before making any new mutation.
    for target in document['targets']:
        key = target['id']
        row = refs.get(key)
        last = progress.get(key, target)
        if last.get('number') and (not row or row['number'] != last['number']):
            raise RuntimeError(f'{key}: planned/checkpoint issue identity changed.')
        if row:
            actual = digest(managed(row['body'], key))
            wanted = last.get('managed_sha256', last.get('expected_managed_sha256'))
            if wanted is None:
                # Recover unknown outcome after a create: only an exact generated body qualifies.
                candidates = [bodies(data, refs)[key], (directory / f'{key}.md').read_text(encoding='utf-8').rstrip('\n')]
                pending_file = directory / f'write-{key}.md'
                if pending_file.exists():
                    candidates.append(pending_file.read_text(encoding='utf-8').rstrip('\n'))
                if managed(row['body'], key) not in candidates or row['title'] != target['title']:
                    raise RuntimeError(f'{key}: unexpected remote marker; refuse to adopt it.')
            elif actual != wanted or row['title'] != (last['title'] if key in progress else target['old_title']):
                raise RuntimeError(f'{key}: remote edit since plan/checkpoint; reconcile first.')
            expected[key] = {'number': row['number'], 'title': row['title'], 'managed_sha256': actual}
    for target in document['targets']:
        key = target['id']
        if key in refs:
            continue
        body = bodies(data, refs)[key]
        body_file = directory / f'write-{key}.md'
        body_file.write_text(body + '\n', encoding='utf-8')
        url = gh('issue', 'create', '--repo', REPO, '--title', target['title'],
                 '--body-file', str(body_file), parse=False)
        match = re.fullmatch(r'https://github\.com/' + re.escape(REPO) + r'/issues/(\d+)', url)
        if not match:
            raise RuntimeError(f'{key}: create result unknown; rerun same plan, do not blindly recreate.')
        row = read_issue(int(match[1]))
        if row['title'] != target['title'] or managed(row['body'], key) != body:
            raise RuntimeError(f'{key}: created body/title readback mismatch.')
        refs[key] = row
        expected[key] = {'number': row['number'], 'title': row['title'], 'managed_sha256': digest(body)}
        progress[key] = expected[key]
        write_json(checkpoint, progress)
        print(json.dumps({'created': key, 'url': url}), flush=True)
    final = bodies(data, refs)
    for target in document['targets']:
        key = target['id']
        row = read_issue(refs[key]['number'])
        current = managed(row['body'], key)
        if digest(current) != expected[key]['managed_sha256'] or row['title'] != expected[key]['title']:
            raise RuntimeError(f'{key}: concurrent remote edit; publication stops without overwriting.')
        if current != final[key] or row['title'] != target['title']:
            body_file = directory / f'write-{key}.md'
            body_file.write_text(merge(row['body'], key, final[key]), encoding='utf-8')
            gh('issue', 'edit', str(row['number']), '--repo', REPO, '--title', target['title'],
               '--body-file', str(body_file), parse=False)
        progress[key] = {'number': row['number'], 'title': target['title'], 'managed_sha256': digest(final[key])}
        write_json(checkpoint, progress)
        print(json.dumps({'linked': key, 'number': row['number']}), flush=True)
    verify_plan(directory, write_receipt=True)


def verify_plan(directory, write_receipt=False):
    document, data = read_plan(directory)
    refs = issues()
    final = bodies(data, refs)
    records = []
    for key, title in definitions(data):
        row = refs.get(key)
        if not row or row['title'] != title or managed(row['body'], key) != final[key]:
            raise RuntimeError(f'{key}: final readback failed.')
        records.append({'id': key, 'number': row['number'], 'url': row['url'], 'title': title,
                        'state': row['state'], 'managed_sha256': digest(final[key])})
    receipt = {'schema': 'byzantine_github_publication/1', 'repo': REPO,
               'verified_at_utc': stamp(), 'source_reviewed': data['reviewed'],
               'source_base_commit': document['source_base_commit'],
               'source_sha256': document['source_sha256'],
               'parent_count': len(data['deliverables']),
               'child_count': sum(len(p['items']) for p in data['deliverables']),
               'publication_incident_url': f'https://github.com/{REPO}/issues/4',
               'issues': records}
    if write_receipt:
        write_json(RECEIPT, receipt)
    print(json.dumps({'verified': len(records), 'parents': receipt['parent_count'],
                      'children': receipt['child_count'], 'source_sha256': receipt['source_sha256']}), flush=True)


def verify_receipt(path):
    receipt = json.loads(path.read_text(encoding='utf-8'))
    if receipt['repo'] != REPO or receipt['schema'] != 'byzantine_github_publication/1':
        raise RuntimeError('Unsupported receipt/repository.')
    refs = issues()
    for record in receipt['issues']:
        row = refs.get(record['id'])
        if (not row or row['number'] != record['number'] or row['title'] != record['title']
                or digest(managed(row['body'], record['id'])) != record['managed_sha256']):
            raise RuntimeError(f'{record["id"]}: receipt readback mismatch; reconcile without overwriting.')
    print(json.dumps({'receipt_readback_verified': len(receipt['issues']),
                      'verified_at_utc': stamp()}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--plan', type=Path)
    modes.add_argument('--publish', type=Path)
    modes.add_argument('--verify', type=Path)
    modes.add_argument('--verify-receipt', type=Path)
    args = parser.parse_args()
    if args.plan:
        plan(args.plan)
    elif args.publish:
        publish(args.publish)
    elif args.verify:
        verify_plan(args.verify)
    else:
        verify_receipt(args.verify_receipt)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, subprocess.TimeoutExpired) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
