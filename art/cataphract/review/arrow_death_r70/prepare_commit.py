"""Generate a private, compare-and-swap scoped commit runner; never sweep checkout."""
from pathlib import Path
H=Path(__file__).resolve().parent
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/arrow_death_r70')
t=(W.parent/'lance_drop_r69/commit_scoped.py').read_text(encoding='utf-8')
t=t.replace("out=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/lance_drop_r69')","out=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/arrow_death_r70')")
t=t.replace("owned=['art/cataphract/review/lance_drop_r69','art/cataphract/review/border_death_r68/README.md'","owned=['art/cataphract/review/arrow_death_r70','art/cataphract/review/lance_drop_r69/author_approval.json'")
t=t.replace("['Ordinary mounted death R68','Spear death drop R69']","['Arrow death R70','Spear death drop R69']")
t=t.replace("else 'Ordinary mounted death R68'","else 'Arrow death R70'")
start=t.index("message.write_text(");end=t.index('\n# No configured',start)
t=t[:start]+"message.write_text('art(cataphract): add horse arrow to approved death\\n\\nPreserve the full R69 fall, corrected spear and native garments.\\nCopy the approved Border Rider horse arrow and attach to front armor.\\nKeep the rider blood pool full through the final frames.385-phase\\nprotected geometry/pose comparison and769-phase attachment checks;\\ncomplete three-view native preview. R69 approval recorded; R70 proposed.\\nNo sprites, runtime, installation or game launch.\\n\\nAgent: Sol (ChatGPT Codex)\\n',encoding='utf-8')"+t[end:]
t=t.replace('commit: centered Cataphract death lance','commit: Cataphract horse arrow death')
(W/'commit_scoped.py').write_text(t,encoding='utf-8')
print('Generated private scoped runner; not committed until review checks complete.')
