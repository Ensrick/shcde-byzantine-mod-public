# Execution and inspection notes

R67 medium completed201 saved matrix and201 actual saved geometry checks with
the original scalar extraction. Its source entry was extended after Python
parsed it, so its receipt's on-disk bake hash is not a compiled-execution hash.
`medium/execution_metadata.json` preserves that distinction; the receipt is
unchanged and the pre-edit recipe is archived. Do not infer a captured bytecode
hash from process timestamps. No animation, material, geometry or gate changed.

Subsequent R67 downward and R68 bake entries use bulk evaluated coordinate
extraction only for saved-scene geometry checks. Admission requires equal
triangle indices, world positions within2 micrometres and an identical native
check result at entry. The comparison report must exist before that path is
claimed. Every selected half/integer phase still runs the original checks;
the helper is restored outside that check. Failure must stop the job.

For later work: freeze the executable entry and dependency hashes before
launching. Keep those bytes immutable until the process exits. A final hash of
the on-disk source alone cannot identify already-parsed Python code. Do not
replace prior receipts to make a reproduction appear cleaner.

R68 preflight also caught a remaining integer-only shape-key name format.
Half-frame capture uses an integer half-phase index for the name, with exactly
the same coordinates and times. The pre-correction text is archived separately;
it was not launched. Numerical checks and actual save/reopen remain necessary.

Contact sheets are native rendered frame inspections, not realtime playback.
They cover every rendered view frame. Scene verification covers more sampled
phases, but neither certifies continuous clearance or every equipment variant.
This round has no sprites, runtime installation or game test.
