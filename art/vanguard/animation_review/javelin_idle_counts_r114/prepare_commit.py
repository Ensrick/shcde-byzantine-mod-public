"""Prepare the existing row-owned temporary-index commit route for this case."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
text = (HERE.parent / 'javelin_count1_r113/commit_owned.py').read_text()
text = text.replace("'art/vanguard/animation_review/javelin_count1_r113',", "'art/vanguard/animation_review/javelin_idle_counts_r114',")
text = text.replace('javelin_count2_r112/approve.py', 'javelin_count1_r113/approve.py').replace('javelin_count2_r112/approval.json', 'javelin_count1_r113/approval.json')
text = text.replace('Vanguard last-javelin throw R113 and R112 author approval', 'Vanguard reduced-count relaxed idles R114 and R113 approval')
text = text.replace('art/vanguard/animation_review/javelin_count1_r113/, own approval/checklist rows', 'art/vanguard/animation_review/javelin_idle_counts_r114/, own approval/checklist rows')
text = text.replace('R112 two-javelin throw3D-APPROVED', 'R113 last-javelin throw3D-APPROVED')
text = text.replace('R112 two-javelin throw 3D-APPROVED by author. R113 last-javelin derivative PROPOSED', 'R113 last-javelin throw 3D-APPROVED by author. R114 one/two-javelin relaxed idles PROPOSED')
text = text.replace("prefix='vanguard-r113-'", "prefix='vanguard-r114-'")
text = text.replace('art(vanguard): approve count2 and review last-javelin throw', 'art(vanguard): approve last throw and review reduced-count relaxed idles')
text = text.replace('Record exact R112 author approval. Prepare an independently checked visibility-only last-javelin derivative with full multi-angle material review. Body/arm, grip, equipment and materials stay exact; author approval of R113 and native export/install remain pending.', 'Record exact R113 author approval. Prepare one- and two-javelin relaxed idle derivatives from approved R105, changing surplus-spare visibility only. Saved motion/model/material comparisons and complete matched-count material review passed; author approval of R114 and native export/install remain pending.')
p = HERE / 'commit_owned.py'
assert not p.exists()
p.write_text(text)
