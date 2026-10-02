from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
note='''\n\n### Hoplite selected death approval and blood export — 2026-10-02

Author: "That will do, let's use that, we'll need blood pooling for both and
then get it set in-game". R4 knees-first forward/melee death is APPROVED
(source commit 271e450). R2 ranged/arrow remains APPROVED. Add blood beneath
both settled poses and export/install these two motions across all seven
shield and two beard appearances. Reuse R4 for both non-arrow native death
blocks, including Maceman/siege causes; R2 fills the arrow block. Preserve all
other appearances, actions, shadow-free climbing, audio, config and runtime.
This author request explicitly authorizes the art-only in-game installation.
Recipes and receipts: `art/hoplite/deaths_game_ready_r1/`.
'''
for p in (ROOT/'DESIGN.md',HERE.parent/'APPROVALS.md'):
 text=p.read_text(encoding='utf-8');assert 'Hoplite selected death approval and blood export' not in text
 p.write_text(text+note,encoding='utf-8')
(HERE/'design_note.txt').write_text(note,encoding='utf-8')
