<!-- byzantine-defect: E-02 -->
# Arabian Swordsman developer Cheer mapping

State: PROPOSED source correction; not installed or accepted. E-02 remains open
for the other unmapped stock troops and live visual acceptance.

The maintained selector omitted global model 195 from both eligibility and slot
selection. The correction adds its documented 304–319 victory artwork when the
native slot is in its 320–335 idle block. It preserves the existing developer
audition clock and never changes AI state or native victory timers.

The native table at RVA `0x330500` repeats a 32-pose motif three times. The
existing audition has 28 poses, so this mapping shortens only the opening
phase-1 hold from five poses to one. Every subsequent phase change and the
terminal pose remain. This is a 3.5-second audition, not the full native
12-second victory timeline. Timing and appearance need the author's review.

Offline evidence is under
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/stock-cheer/`.
`FINAL_MAINTAINED_SOURCE_HANDOFF.json` pins the source and independent review.
The existing `CheckEditorCheer` fails with the original selector and passes
with the correction, using the actual maintained checks project. The focused
probe checks all 17,920 supported slot/time/facing combinations, 29,061 refusal
cases and 430,080 unchanged existing-route results. Both candidate check builds
have zero warnings or errors and preserve all 60 captured inputs.

Unchanged drawing callers were inspected in source and installed IL. Their
eligibility and slot-selection calls remain in place; this does not execute
Unity drawing. The fixture does not supply actual chimp/sprite loading,
map/object pools, transforms, frame timing or texture resolution. Those concrete
boundaries, the remaining stock mappings and author visual acceptance stay open.
No runtime plugin, live metadata, sound or configuration was changed.
