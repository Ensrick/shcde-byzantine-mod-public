"""Validate the delivery work items and render their section in ISSUES.md.

The JSON is the structured form of that section, not a second defect backlog.
Per-action author verdicts and installed receipts remain with their owners.
No acceptance state is inferred from a build, installation or source approval.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = b'<!-- project-delivery:start -->'
END = b'<!-- project-delivery:end -->'
STATES = {'open', 'staged', 'QA', 'accepted', 'later', 'moot'}


def load_and_check():
    data = json.loads((ROOT/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
    ids = set()
    for parent in data['deliverables']:
        assert parent['id'] not in ids, parent['id']
        ids.add(parent['id'])
        assert parent['scope'] in ('core', 'companion', 'later', 'separate')
        assert parent['items'], parent['id']
        for item in parent['items']:
            assert item['id'] not in ids, item['id']
            ids.add(item['id'])
            assert item['status'] in STATES, item['id']
            assert isinstance(item.get('required', True), bool), item['id']
            assert item['acceptance'].strip(), item['id']
            assert item['evidence'].strip(), item['id']
            if item['status'] == 'accepted':
                assert item.get('author_acceptance'), item['id']
        for source in parent['sources']:
            assert (ROOT/source).exists(), source
    for parent in data['deliverables']:
        for item in parent['items']:
            for dependency in item.get('depends_on', []):
                assert dependency in ids, (item['id'], dependency)
    nodes = {p['id']: p for p in data['deliverables']}
    nodes.update({i['id']: i for p in data['deliverables'] for i in p['items']})
    visiting, visited = set(), set()

    def visit(key):
        assert key not in visiting, 'Dependency cycle: '+key
        if key in visited:
            return
        visiting.add(key)
        node = nodes[key]
        dependencies = ( [i['id'] for i in node['items'] if i.get('required', True)]
                        if 'items' in node else node.get('depends_on', []))
        for dependency in dependencies:
            visit(dependency)
        visiting.remove(key)
        visited.add(key)
        if node.get('status') == 'accepted':
            for dependency in dependencies:
                target = nodes[dependency]
                state = parent_state(target) if 'items' in target else target['status']
                assert state in ('accepted', 'moot'), (key, 'unaccepted dependency', dependency)

    for key in nodes:
        visit(key)
    return data


def parent_state(parent):
    # Later/companion scope is visible but never silently promoted into core.
    if parent['scope'] == 'later':
        return 'later'
    required = [i for i in parent['items'] if i.get('required', True)]
    if not required:
        return 'later'
    return 'accepted' if all(i['status'] in ('accepted', 'moot')
                             for i in required) else 'open'


def cell(value):
    return str(value).replace('|', '\\|').replace('\n', ' ')


def render(data):
    lines = [START.decode(), '## Project delivery work items', '',
             'Reviewed '+data['reviewed']+'. '+data['description'], '',
             'GitHub mirror: [scope/completion index](https://github.com/Ensrick/'
             'shcde-byzantine-mod-builds/issues/5). '
             '[Publication guide](tools/GITHUB_WORK_ITEMS.md) and '
             '[verified issue mapping](PROJECT_GITHUB_PUBLICATION.json). '
             'The mirror records a dated snapshot; these owned local items '
             'remain the current source record.', '',
             '**Completion:** '+data['completion_rule'], '',
             'The table below separates a whole deliverable from the completed '
             'parts inside it. Existing approvals remain valid; review changed '
             'parts only. `open` on a parent does not erase its accepted children. '
             'The evidence column records what is known; acceptance describes '
             'what still closes that work item.', '',
             '| ID | Deliverable | Scope | Whole deliverable | Completed/current parts | Remaining work |',
             '|---|---|---|---|---|---|']
    for parent in data['deliverables']:
        lines.append('| '+' | '.join(cell(v) for v in (
            parent['id'], parent['title'], parent['scope'], parent_state(parent),
            parent['current_parts'], parent['remaining']))+' |')
    for parent in data['deliverables']:
        links = ', '.join('['+Path(p).name+']('+p.replace(' ', '%20')+')'
                          for p in parent['sources'])
        lines += ['', '### '+parent['id']+' - '+parent['title'], '',
                  'Authority: '+links+'. Owner: '+parent['owner']+'.', '',
                  '| Work item | State | Evidence/current result | Acceptance / remaining deliverable |',
                  '|---|---|---|---|']
        for item in parent['items']:
            text = item['id']+' - '+item['title']
            acceptance = item['acceptance']
            if item.get('depends_on'):
                acceptance += ' Depends on: '+', '.join(item['depends_on'])+'.'
            lines.append('| '+' | '.join(cell(v) for v in (
                text, item['status'], item['evidence'], acceptance))+' |')
    lines += ['', 'Maintain these work-item states when the owning session records '
              'a changed source approval, installation, rejection or live verdict. '
              'Rejected deployment reopens its delivery item while retaining '
              'unchanged source approvals. Parent completion is calculated from '
              'the children, never assigned from a version number. Detailed '
              'animation rows remain in the linked unit checklists. The existing '
              'lettered rows below retain the defect history.', '', END.decode(), '']
    return '\n'.join(lines).encode('utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--render', action='store_true')
    args = parser.parse_args()
    data = load_and_check()
    section = render(data)
    path = ROOT/'ISSUES.md'
    before = path.read_bytes()
    if START in before:
        assert before.count(START) == before.count(END) == 1
        start = before.index(START)
        end = before.index(END)+len(END)
        if before[end:end+1] == b'\n':
            end += 1
        current = before[start:end]
        after = before[:start]+section+before[end:]
        assert after[:start] == before[:start]
        assert after[start+len(section):] == before[end:]
    else:
        assert END not in before
        split = before.index(b'\n')+1
        current = b''
        after = before[:split]+b'\n'+section+before[split:]
        assert after[split+1+len(section):] == before[split:]
    if args.render:
        path.write_bytes(after)
    else:
        assert current == section, 'ISSUES.md delivery section needs --render'
    core = [p for p in data['deliverables'] if p['scope'] == 'core']
    count = sum(len(p['items']) for p in data['deliverables'])
    print(f'PASS: {len(data["deliverables"])} parent deliverables, {count} child work items; '
          f'{sum(parent_state(p)=="accepted" for p in core)}/{len(core)} core parents accepted. '
          'Existing ledger bytes outside the owned section preserved.')


if __name__ == '__main__':
    main()
