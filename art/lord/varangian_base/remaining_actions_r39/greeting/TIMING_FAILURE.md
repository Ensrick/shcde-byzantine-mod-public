# Native timing preparation correction

The first offline reader incorrectly required every native greeting order to visit all48
phases. Actual `greet_4` stops at37 and plays shorter forward/reverse sections. The assertion
failed before any model/Blender action was launched. `NATIVE_TIMING_failed_empty.txt` preserves the
zero-byte JSON output created by opening the destination before source validation finished;
the `.txt` suffix prevents anyone mistaking this empty failed artifact for a valid receipt.

Correction: validate every entry belongs to1..48, retain all source orders exactly, and prepare
the complete result before opening its new receipt. No native phase order was altered to fit
the code. Full48-pose coverage belongs to the shared bank, not each variant. This is source-table
validation only, not proof that a new motion looks correct when the game reverses it.
