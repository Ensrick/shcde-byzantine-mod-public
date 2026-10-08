"""Derive the scoped temporary-index commit helper; do not commit other chats."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
text = (HERE.parent / 'javelin_count2_r112/commit_owned.py').read_text()
start = text.index('own = [')
end = text.index('\nmarker =', start)
text = text[:start] + '''own = [
    'art/vanguard/animation_review/javelin_count1_r113',
    'art/vanguard/animation_review/javelin_count2_r112/approve.py',
    'art/vanguard/animation_review/javelin_count2_r112/approval.json',
    'art/vanguard/APPROVALS.md',
    'art/vanguard/animation_review/CURRENT_REVIEW.json',
    'art/vanguard/animation_review/GAME_STATE_CHECKLIST.md'
]''' + text[end:]
text = text.replace('Vanguard two-javelin throw R112 and R111/R106 author approvals', 'Vanguard last-javelin throw R113 and R112 author approval')
text = text.replace('art/vanguard/animation_review/javelin_count2_r112/, own approval/checklist rows', 'art/vanguard/animation_review/javelin_count1_r113/, own approval/checklist rows')
text = text.replace('R111 throw and corrected R106 walk/sprint 3D-APPROVED by author. R112 two-javelin derivative PROPOSED', 'R112 two-javelin throw 3D-APPROVED by author. R113 last-javelin derivative PROPOSED')
text = text.replace("prefix='vanguard-r112-'", "prefix='vanguard-r113-'")
text = text.replace('art(vanguard): record approvals and review two-javelin throw', 'art(vanguard): approve count2 and review last-javelin throw')
text = text.replace('Record exact author approval of R111 throwing-arm correction and corrected R106 walk/sprint. Prepare an independently checked visibility-only two-javelin derivative, with full multi-angle material review; author approval and native export/install remain pending. Preserve rejected trial and verification resource notes.', 'Record exact R112 author approval. Prepare an independently checked visibility-only last-javelin derivative with full multi-angle material review. Body/arm, grip, equipment and materials stay exact; author approval of R113 and native export/install remain pending.')
p = HERE / 'commit_owned.py'
assert not p.exists()
p.write_text(text)
print('R113 scoped commit helper prepared.')
