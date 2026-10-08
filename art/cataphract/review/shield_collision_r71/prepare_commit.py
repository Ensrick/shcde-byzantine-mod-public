"""Generate a row-scoped private-index commit; preserve other owners' work."""
from intake import *
t=(W.parent/'arrow_death_r70/commit_scoped.py').read_text(encoding='utf-8')
t=t.replace("out=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/arrow_death_r70')", "out=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/shield_collision_r71')")
start=t.index('owned=');end=t.index(';ledgers=',start)
t=t[:start]+"owned=['art/cataphract/review/shield_collision_r71','art/cataphract/CURRENT_RIDER_REVIEW.json','art/cataphract/APPROVALS.md']"+t[end:]
t=t.replace("['Arrow death R70','Spear death drop R69']", "['Shield death collisions R71']").replace('assert len(logrows)==2','assert len(logrows)==1')
t=t.replace("key='Spear death drop R69' if 'Spear death drop R69' in row else 'Arrow death R70'", "key='Shield death collisions R71'")
start=t.index('message.write_text(');end=t.index('\n# No configured',start)
t=t[:start]+"message.write_text('art(cataphract): preview rigid shield death collisions\\n\\nPreserve the approved complete fall and all original body/fist/cloth/\\npole/arrow/blood geometry and motion. Simulate released round and\\nwhite-chevron teardrop shields against closed anatomical hulls and\\nground; preserve grip cavities.385 saved contact/preservation phases\\nper candidate, complete three-angle native previews. Retain failed\\ntrials and false orphan-paint floor diagnostics. Other teardrop\\ngeometry and attachment choice remain pending; no game installation.\\n\\nAgent: Sol (ChatGPT Codex)\\n',encoding='utf-8')"+t[end:]
t=t.replace('commit: Cataphract horse arrow death','commit: Cataphract shield death collision previews')
(W/'commit_scoped.py').write_text(t,encoding='utf-8')
