"""Record author acceptance after viewing R87 and the combined eight-aim bank."""
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
path = ROOT / 'CURRENT_ART.json'
data = json.loads(path.read_text(encoding='utf-8'))
item = data['riding_front_left_review']
assert 'author_review' not in item
verdict = "Didn't we do this one? Good, next! All 8 look good!"
item['status'] = 'Shown R87 front-left shot and combined eight-aim riding bank accepted by author, 2026-10-04. No export or installation.'
item['author_review'] = dict(status='accepted_shown_action', date='2026-10-04', verdict=verdict,
    scope='Shown front-left shot and complete combined R80–R87 riding-aim overview; other horse facings, cloth, transitions and installation remain pending.')
item['pending'].remove('Author playback review of this front-left riding action')
item['pending'].remove('Combined eight-aim review and remaining horse facings')
item['pending'].insert(0, 'Remaining horse facings and native sprite-layer coverage')
names = ['riding_shot_review', 'riding_diagonal_review', 'riding_right_review',
         'riding_rear_right_review', 'riding_rear_review', 'riding_rear_left_review',
         'riding_left_review', 'riding_front_left_review']
assert all(data[n]['author_review']['status'] == 'accepted_shown_action' for n in names)
video = ROOT / 'review/riding_front_left_r87/eight_riding_aims.mp4'
data['riding_eight_aim_bank_review'] = dict(
    review='art/border_rider/review/riding_front_left_r87/README.md',
    video='art/border_rider/review/riding_front_left_r87/eight_riding_aims.mp4',
    video_sha256=hashlib.sha256(video.read_bytes()).hexdigest(),
    author_review=dict(status='accepted_shown_bank', date='2026-10-04', verdict=verdict),
    scope='Eight relative riding-shot aims with one horse facing. Does not approve 8×8 sprite coverage, stationary assembly, mantle, transitions or runtime timing.',
    installed=False)
path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
readme = ROOT / 'review/riding_front_left_r87/README.md'
readme.write_text(readme.read_text(encoding='utf-8') + '''\n## Author approval

2026-10-04: “Didn't we do this one? Good, next! All 8 look good!” R87 and the
complete combined R80–R87 riding-aim overview are accepted. Keep this bank;
do not restart individual direction reviews. Original media labels/receipts
retain their generation-time pending status; CURRENT_ART and this verdict
record subsequent approval. Other horse facings, stationary assembly, mantle,
transitions, timing, sprite export and installation remain pending.
''', encoding='utf-8')
