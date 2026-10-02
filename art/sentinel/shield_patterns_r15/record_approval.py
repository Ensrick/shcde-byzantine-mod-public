"""Record the author's exact R15 acceptance without changing render inputs."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent
registry=json.loads((HERE/'manifest.json').read_text())
for p in registry['patterns']:
    source=UNIT/p['candidate']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==p['candidate_sha256']
    p['status']='approved current shield pattern'
registry.update(scope='All seven current Sentinel shield patterns approved for this art inventory. No runtime/randomizer, sprite installation or animation certification.',
                author_words="Yes, that's good! Let's use that",retained_approved_numbers=list(range(1,8)),revised_numbers=[],added_numbers=[],approval_date='2026-10-02')
(HERE/'APPROVED_PATTERNS.json').write_text(json.dumps(registry,indent=2))
approval={'date':'2026-10-02','candidate':'shield_patterns_r15/diamond_ring/Sentinel_diamond_ring_R15.blend',
          'candidate_sha256':registry['patterns'][6]['candidate_sha256'],'author_words':"Yes, that's good! Let's use that",
          'scope':'R15 twelve-diamond paint size, shape, color and placement','status':'Accepted. Other six current designs remain accepted; no general animation or whole-unit fit reapproval.'}
(HERE/'approval.json').write_text(json.dumps(approval,indent=2))
tracker=json.loads((UNIT/'CURRENT_REVIEW.json').read_text())
tracker.update(request='Use accepted R15 diamond ring; all seven current shield designs retained',
               current_candidate_note='Accepted diamond scene; all seven patterns approved, no default selected',status='all_seven_current_shield_patterns_approved',
               last_author_verdict=approval,shield_author_feedback=approval,
               shield_fit='Accepted R10 geometry/gear plus all seven current shield paint layouts: R11 1/2/6, R12 3/4/5, R15 7. Approvals are shield-specific; prior pose/gear/motion limitations remain as recorded. No sprite/runtime changes.')
tracker['pattern_selection'].update(current_approved_numbers=list(range(1,8)),pending_current_numbers=[],approved_version='R11 1/2/6; R12 3/4/5; R15 7',registry='shield_patterns_r15/APPROVED_PATTERNS.json')
(UNIT/'CURRENT_REVIEW.json').write_text(json.dumps(tracker,indent=2))
