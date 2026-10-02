"""Reuse the metadata installer's preservation/rollback checks for shadow-free pages."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
code=(HERE.parent/'ladder_alignment_r4/install.ps1').read_text()
changes={
    'static horizontal ladder pivots and their unit inventory':'shadow-free climbing pages and their unit inventory',
    'hoplite_ladder_alignment_r4_export/1':'hoplite_ladder_no_shadow_r5_export/1',
    '$export.frames_checked -ne 1440':'$export.frames_checked -ne 1344',
    '(manifest\\.json|frames\\.tsv)':'(manifest\\.json|page\\d+(_m)?\\.png)',
    'hoplite-ladder-alignment-r4':'hoplite-ladder-no-shadow-r5',
    'hoplite_ladder_alignment_r4_install/1':'hoplite_ladder_no_shadow_r5_install/1',
    "author='Displaced off to the side by about the width of the ladder';approvedMotionCommit='7ce88fd';baselineInstallCommit='e956042';appearances=14;checkedPivots=1440;changedPivots=1080;newUniqueFrames=0":
        "author='The ladder animation is good; they do not need a shadow while climbing';approvedMotionCommit='7ce88fd';baselineInstallCommit='fe5147f';appearances=14;uniqueFramesChecked=1344;installedFrames=1440;groundShadow=$false;allFrameTablesUnchanged=$true",
    "checks='All 1,440 climb pivots checked; constant per-facing translation; vertical pivots/cycle movement/pixels unchanged; complete 29,540-frame package decoded; PreviewChecks passed.';maxHorizontalShiftErrorPx=$export.max_horizontal_shift_error_px;screenShiftXPx=@($export.measurement.facings | ForEach-Object { $_.correction_screen_x_px })":
        "checks='All 1,344 unique climb frames compared to original Cycles body RGBA; ground shadow omitted; opaque body and every frame-table field unchanged; complete 29,540-frame package decoded; PreviewChecks passed.';shadowOnlyPixelsRemoved=$export.shadow_only_pixels_removed_unique_frames",
    'hopliteLadderAlignmentR4':'hopliteLadderNoShadowR5',
    'liveAlignmentVerified=$false':'liveNoShadowVerified=$false',
}
for old,new in changes.items():assert old in code,old;code=code.replace(old,new)
(HERE/'install.ps1').write_text(code,encoding='utf-8',newline='\n')
print('Prepared shadow-free-climb-only installer.')
