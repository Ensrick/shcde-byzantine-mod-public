"""Adapt the existing isolated-index commit helper without broad staging."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
s = (HERE.parent / 'javelin_attentive_counts_r115/commit_owned.py').read_text(encoding='utf-8')
s = s.replace("'art/vanguard/animation_review/javelin_attentive_counts_r115',", "'art/vanguard/animation_review/javelin_walk_counts_r116',")
s = s.replace('javelin_idle_counts_r114/approve.py', 'javelin_attentive_counts_r115/approve.py')
s = s.replace('javelin_idle_counts_r114/approval.json', 'javelin_attentive_counts_r115/approval.json')
s = s.replace('Vanguard reduced-count attentive idles R115 and R114 approval', 'Vanguard reduced-count walk R116 and R115 approval')
s = s.replace('art/vanguard/animation_review/javelin_attentive_counts_r115/, own approval/checklist rows', 'art/vanguard/animation_review/javelin_walk_counts_r116/, own approval/checklist rows')
s = s.replace('R114 reduced-count relaxed idles 3D-APPROVED by author. R115 one/two-javelin attentive idles PROPOSED', 'R115 reduced-count attentive idles 3D-APPROVED by author. R116 one/two-javelin walk PROPOSED')
s = s.replace("prefix='vanguard-r115-'", "prefix='vanguard-r116-'")
s = s.replace('art(vanguard): approve relaxed variants and review reduced-count attentive idles', 'art(vanguard): approve attentive variants and review reduced-count walk')
s = s.replace('Record exact R114 author approval. Prepare one- and two-javelin attentive idle derivatives from approved R108, changing surplus-spare visibility only. Saved motion/model/material comparisons and complete matched-count material review passed; author approval of R115 and native export/install remain pending.', 'Record exact R115 author approval. Prepare one- and two-javelin walk derivatives from approved R106, changing surplus-spare visibility only. Saved motion/model/material comparisons and complete matched-count material review passed; author approval of R116 and native export/install remain pending.')
s = s.replace("read_text())", "read_text(encoding='utf-8'))")
p = HERE / 'commit_owned.py'
assert not p.exists()
p.write_text(s, encoding='utf-8')
print('R116 isolated commit scope prepared.')
