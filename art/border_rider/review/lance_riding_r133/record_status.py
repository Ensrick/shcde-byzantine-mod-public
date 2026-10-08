"""Append only this review's owned ledger evidence; do not rewrite other rows."""
import json,re,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
marker=' R133 spear-and-shield riding source preview (2026-10-08):'
addition=marker+' complete approved-source gallop with level lance-ready grip, forearm shield, saddle-cased bow and fresh cape. Reopened original model/fingers/native limits and 25 source horse surfaces preserved; 49 native attachment samples, exact cloth seam and sampled cape/equipment contacts clear. Native Cycles full-horse media in art/border_rider/review/lance_riding_r133/README.md; remaining work in its TODO.md. PROPOSED only: author verdict, slower playback, other equipment poses, final facings/layers/variants, export and game acceptance pending. No install.'
ids=['U-BOR-03','U-BOR-05','U-BOR-06']
p=R/'PROJECT_WORK_ITEMS.json';old=p.read_bytes();b=old
for k in ids:
 at=b.index(('"id": "'+k+'"').encode());end=b.index(b'"acceptance"',at);part=b[at:end]
 m=re.search(rb'("evidence"\s*:\s*)("(?:[^"\\]|\\.)*")',part);s=json.loads(m.group(2))
 if marker in s:continue
 part=part[:m.start(2)]+json.dumps(s+addition,ensure_ascii=False).encode()+part[m.end(2):];b=b[:at]+part+b[end:]
assert p.read_bytes()==old,'Another session updated the board during reconciliation'
p.write_bytes(b)
p=R/'WORK_LOG.md';b=p.read_bytes();old=b'| 2026-10-08 | Sol (Border Rider art) | Spear-and-shield riding R133 | art/border_rider/review/lance_riding_r133/; owned U-BOR-03/05 evidence | ACTIVE: preserve approved gallop, anatomy and materials; separate lance-in-hand, bow-cased riding candidate with fresh cape/contact review. No game/desktop control or installation. |'
new=b'| 2026-10-08 | ~~Sol (Border Rider art)~~ | Spear-and-shield riding R133 | art/border_rider/review/lance_riding_r133/; owned U-BOR-03/05/06 evidence | PROPOSED complete gallop review: approved gait/ready grip, saddle-cased bow, round forearm shield, fresh looped cape; saved preservation and attachment RED/GREEN plus complete native material previews. Checklist reconciled; author verdict/export/runtime/game QA remain open. No installation or desktop/game use. |'
assert old in b or new in b;p.write_bytes(b.replace(old,new))
section='\n\n## R133 spear-and-shield riding review (2026-10-08)\n\nPROPOSED complete source gallop with approved R130 level lance-ready grip,\nround shield on the forearm and bow cased at the saddle. Fresh cape, all\ncurve-based case details, reopened preservation/attachment checks and full-horse\nproduction-material media: [R133 review](review/lance_riding_r133/README.md).\n\nLatest author instruction supersedes earlier R130-R132 changeover gates:\nweapon states switch instantly; no draw/stow/catch animation is required.\nThe approved R130/R131 states remain protected; R132 is retained history.\n[Current remaining tasks](review/lance_riding_r133/TODO.md) distinguish source\napprovals from final export, installation and gameplay acceptance.\nR133 author verdict, slower playback and all other delivery gates remain open.\nNo sprite export or installation has been performed.\n'
p=R/'art/border_rider/ANIMATION_CHECKLIST.md';b=p.read_bytes()
if b'## R133 spear-and-shield riding review' not in b:p.write_bytes(b+section.encode())
print('R133 owned checklist/board/log evidence updated without changing acceptance states')
