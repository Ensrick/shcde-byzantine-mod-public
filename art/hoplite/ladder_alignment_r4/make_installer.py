"""Reuse the previous narrow art installer with a metadata-only scope and new receipt."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
code=(HERE.parent/'game_ready_ladder_r3/install.ps1').read_text()
replacements={
    'approved private ladder tracks and their unit inventory':'static horizontal ladder pivots and their unit inventory',
    'hoplite_ladder_r3_export/1':'hoplite_ladder_alignment_r4_export/1',
    '$export.unique_new_frames -ne 1344':'$export.frames_checked -ne 1440',
    '(manifest\\.json|frames\\.tsv|page\\d+(_m)?\\.png)':'(manifest\\.json|frames\\.tsv)',
    'hoplite-ladder-art-r3':'hoplite-ladder-alignment-r4',
    'hoplite_ladder_art_r3_install/1':'hoplite_ladder_alignment_r4_install/1',
    "author='That looks right, get it in-game';approvedReviewCommit='7ce88fd';appearances=14;newUniqueFrames=1344":
        "author='Displaced off to the side by about the width of the ladder';approvedMotionCommit='7ce88fd';baselineInstallCommit='e956042';appearances=14;checkedPivots=1440;changedPivots=1080;newUniqueFrames=0",
    "checks='Native rung offsets/ascent/descent all eight directions; complete 29,540-frame package decoded; slots/masks/hash/pixel round-trip/pivots verified; PreviewChecks passed.'":
        "checks='All 1,440 climb pivots checked; constant per-facing translation; vertical pivots/cycle movement/pixels unchanged; complete 29,540-frame package decoded; PreviewChecks passed.';maxHorizontalShiftErrorPx=$export.max_horizontal_shift_error_px;screenShiftXPx=@($export.measurement.facings | ForEach-Object { $_.correction_screen_x_px })",
    'hopliteLadderArtR3':'hopliteLadderAlignmentR4',
}
for old,new in replacements.items():
    assert old in code,old
    code=code.replace(old,new)
(HERE/'install.ps1').write_text(code,encoding='utf-8',newline='\n')
print('Prepared metadata-only installer.')
