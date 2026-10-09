"""Record this speed option and only the four owned ledger rows."""
import hashlib
import json
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, check=True).stdout

current = json.loads((HERE / 'CURRENT.json').read_text())
assert current['state'] == 'PROPOSED_SPEED_OPTION'
assert not current['exported'] and not current['installed'] and not current['promotion_allowed']
media = json.loads((HERE / 'media/media_receipt.json').read_text())
assert media['agent_review'] != 'pending' and media['gif_pixels_identical']
assert media['decoded_gif_frames'] == 38 and media['video']['decoded_frames'] == 123
assert sha(HERE / 'media/media_receipt.json') == current['media_receipt_sha256']
source = json.loads((ROOT / current['source_case']).read_text())
assert sha(source['candidate_file']) == current['candidate_sha256'] == media['candidate_scene_sha256']
assert not source['settling_gate']['passed']
for name, record in media['files'].items():
    assert sha(HERE / 'media' / name) == record['sha256']
paths = [p.relative_to(ROOT).as_posix() for p in HERE.rglob('*')
         if p.is_file() and '__pycache__' not in p.parts]
assert all(Path(p).suffix in {'.py', '.md', '.json', '.gif', '.mp4'} for p in paths)
board = json.loads(git('show', 'HEAD:PROJECT_WORK_ITEMS.json'))
item = next(r for p in board['deliverables'] for r in p['items'] if r['id'] == 'U-ICO-04')
old = item['evidence']
note = (' 2026-10-08 author likes R17 appearance with timing qualification: '
        '"That\'s good, might be a tad too fast." R18 offers 90% whole-clip playback '
        '(1.225 to 1.361111 seconds): art/icon_bearer/review/varangian_cut_timing_r18/CURRENT.json. '
        'All 38 GIF frames retain identical RGB pixels; 123 decoded MP4 frames at90Hz. '
        'Cloth-only versus whole-swing scope remains unconfirmed. Native scene/body/grips/materials '
        'and caches unchanged; prior R17 preservation/contact evidence reused, no fresh native '
        'velocity acceptance claimed. Original cloak-return guard remains RED/open. '
        'No sprite export, scene/runtime change or installation.')
assert note not in old
issue = next(l.decode() for l in git('show', 'HEAD:ISSUES.md').splitlines()
             if l.startswith(b'| U-ICO-04 -'))
assert issue.count(old) == 1
check = json.loads(git('show', 'HEAD:art/icon_bearer/ANIMATION_CHECKLIST.json'))
cut = next(r for r in check['rows'] if r['id'] == 'attack_cut')
pending = {'state': 'proposed_speed_option', 'author_request': 'A slight slowdown after R17',
           'case': current['case'], 'scene_sha256': current['candidate_sha256'],
           'body_motion_review': 'accepted path preserved; playback rate proposed at90%',
           'author_words': current['author_words'],
           'scope': 'whole clip option; cloth-only versus whole-swing clarification pending',
           'rate': 0.9, 'cloth_review': 'R17 appearance liked; original return guard RED/open',
           'exported': False, 'installed': False}
claim = ('| 2026-10-08 | Sol (ChatGPT Codex, Icon Bearer chat) | '
         '~~Varangian cut timing R18~~ | art/icon_bearer/review/varangian_cut_timing_r18/, '
         'own U-ICO-04 and attack_cut pending evidence | PROPOSED SPEED OPTION: '
         '90% whole-clip playback, 1.225 to1.361111 seconds,38 pixel-identical GIF frames '
         'and123 video frames at90Hz. Source/native physics unchanged. Cloth-only scope '
         'unconfirmed; original RED cloak-return evidence remains open. No export/install. |')
rows = [
    {'path': 'PROJECT_WORK_ITEMS.json', 'text': '',
     'replace': [[json.dumps(old, ensure_ascii=False), json.dumps(old + note, ensure_ascii=False)]]},
    {'path': 'ISSUES.md', 'text': '', 'replace': [[issue, issue.replace(old, old + note)]]},
    {'path': 'art/icon_bearer/ANIMATION_CHECKLIST.json', 'text': '',
     'replace': [[json.dumps(cut['pending_revision'], ensure_ascii=False), json.dumps(pending, ensure_ascii=False)]]},
    {'path': 'WORK_LOG.md', 'text': claim, 'after': '# Work log: who is editing what right now'}]
for version in ('HEAD', ':', 'work'):
    for row in rows:
        data = ((ROOT / row['path']).read_bytes() if version == 'work' else
                git('show', (':' + row['path'] if version == ':' else 'HEAD:' + row['path'])))
        for anchor, _ in row.get('replace', []):
            assert data.count(anchor.encode()) == 1, (version, row['path'])
helper = ROOT / 'tools/git/rowcommit.py'
assert sha(helper) == '2b5ecb4e269f0f6a97d67589f46774969345f040894834ecc99a7655d495d5db'
code = helper.read_text()
needle = "data = open(os.path.join(repo, path), 'rb').read().replace(CRLF, LF)"
assert code.count(needle) == 1
# Preserve the official temporary-index/CAS protocol while retaining binary bytes.
code = code.replace(needle, "data = open(os.path.join(repo, path), 'rb').read()\n"
                    "    if os.path.splitext(path)[1] in ('.py', '.md', '.json'): data = data.replace(CRLF, LF)")
if '--dry-run' in sys.argv:
    print('Verified four owned row anchors and', len(paths), 'case files')
    sys.exit(0)
out = Path(source['candidate_file']).parent
token = uuid.uuid4().hex
spec = out / ('timing-record-spec-' + token + '.json')
msg = out / ('timing-record-message-' + token + '.txt')
spec.write_text(json.dumps({'whole': paths, 'rows': rows}, indent=2), encoding='utf-8')
msg.write_text('art(icon-bearer): preview a slight swing slowdown\n\n'
               'R18 timing option from R17 atbdaf7c9655eff43a811c5d356af358a039bd6bc8. '
               'Author: "That\'s good, might be a tad too fast." '
               'Whole-clip rate90%,1.225 to1.361111 seconds.38 decoded GIF frames match '
               'source RGB pixels exactly;123 decoded90Hz video frames. '
               'Exact palette indexing repaired the first blocked encoder probe. '
               'Native source and physics unchanged; prior source preservation audits reused. '
               'Cloth-only scope and original RED cloak-return guard remain open. '
               'No native cadence, sprite export, runtime or install change.\n\n'
               'Agent: Sol (ChatGPT Codex)\n', encoding='utf-8')
wp = ROOT / 'WORK_LOG.md'
lines = wp.read_bytes().splitlines(keepends=True)
matches = [i for i, line in enumerate(lines) if b'Varangian cut timing R18' in line]
assert len(matches) == 1
i = matches[0]
newline = b'\r\n' if lines[i].endswith(b'\r\n') else b'\n'
lines[i] = claim.encode() + newline
wp.write_bytes(b''.join(lines))
sys.argv = [str(helper), str(ROOT), str(spec), str(msg)]
ns = {'__name__': '__main__', '__file__': str(helper)}
exec(compile(code, str(helper), 'exec'), ns)
committed = ns['commit'].strip()
assert len(committed) == 40
for path in paths:
    if Path(path).suffix not in {'.py', '.md', '.json'}:
        assert hashlib.sha256(git('show', committed + ':' + path)).hexdigest() == sha(ROOT / path)
print('SCOPED_COMMIT=' + committed)
