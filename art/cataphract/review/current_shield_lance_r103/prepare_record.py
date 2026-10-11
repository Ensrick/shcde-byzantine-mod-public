"""Derive a private-index evidence commit, explicitly preserving the failed gate."""
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
old=(H.parent/'current_shield_walk_r102/_work/record_r102.py').read_text(encoding='utf8')
q=old.replace('R102','R103').replace('r102','r103').replace('current_shield_walk','current_shield_lance')
q=q.replace("review['native_views_inspected']==236","review['native_views_inspected']==197").replace("==4112 and not any(x['crossing_phases'] for x in checks['variants'].values())","==3216 and sum(bool(x['crossing_phases']) for x in checks['variants'].values())==9").replace("saved['fresh_saved_reopen_phases']==257","saved['fresh_saved_reopen_phases']==201").replace("saved['shield_surface_samples']==10023","saved['shield_surface_samples']==7839")
start=q.index("note='");end=q.index("\nold=",start)
note=' R103 current-scale medium-lance shield compatibility DIAGNOSTIC, contact gate FAILED: art/cataphract/review/current_shield_lance_r103/README.md; checks.json/contact_summary.json/saved_verification.json/self_review.json. All16 R100 libraries on exact approved R93 medium lance;201 integer/half phases,3216 variant and7839 shield-surface samples. Actor/horse/weapon/cloth evaluated signatures exact before/after append and fresh native reopen; protected source and libraries unchanged. Nine teardrop styles cross horse head/bridle during frames11..26.5; all seven small rounds and original round have zero measured crossings.197 actual native views/13 sheets inspected with frame24 contact closeups; two complete2.5sec single-finish clips and verified source/candidate backup. No pose/physics repair. Teardrop lance combination BLOCKED pending separately approved correction; other-action contacts, continuous clearance, positive grip, masks/atlas/routing/install and author/game remain OPEN.'
q=q[:start]+'note='+repr(note)+q[end:]
start=q.index("claim='");end=q.index('\nentry=',start)
claim=next(x for x in (R/'WORK_LOG.md').read_text(encoding='utf8',errors='surrogateescape').splitlines() if x.startswith('2026-10-11 Sol CLAIM Cataphract R103:'))
q=q[:start]+'claim='+repr(claim)+q[end:]
q=q.replace('R103 isolated current-actor shield walk preparation','R103 current-scale medium-lance shield compatibility')
start=q.index("msg.write_text(");end=q.index('\n\ntree=',start)
message='art(cataphract): preserve lance shield contact failure evidence\n\nR103 keeps the approved R93 actor, grip, source motion and physics exact\nthrough201 native phases and fresh saved-scene checks. All16 packaged\nshields checked: nine teardrop styles cross horse head/bridle in\nframes11..26.5; seven small rounds have no measured crossings.\n197 actual native views self-reviewed with dedicated failure closeups.\nComplete2.5sec single-finish clips and native source/candidate backup.\nTeardrop lance gate remains BLOCKED. No pose or physics repair,\nproduction promotion, installation or author/game acceptance invented.\n\nAgent: Sol (ChatGPT Codex)\n'
q=q[:start]+'msg.write_text('+repr(message)+",encoding='utf8')"+q[end:]
q=q.replace("assert backup['all_entries_read_back']","assert backup['all_entries_read_back'];assert checks['status']=='DIAGNOSTIC_CROSSINGS_NEED_REVIEW' and not checks['native_visible_shield_baseline'];assert review['author_review']=='PENDING' and review['contact_gate']=='FAILED_NINE_TEARDROP_STYLES'")
p=H/'_work/record_r103.py';assert not p.exists();p.write_text(q,encoding='utf8');compile(q,str(p),'exec');print('R103 row-owned diagnostic commit helper prepared; not executed.')
