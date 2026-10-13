# Independent fold-damping derivation review

Read-only review of the running `fold002_v1` trial, owned by the cape diagnosis
subagent. No Blender, native builder, runner, solver or production source was
executed or modified by the reviewer. The read-only guard functions are loaded
through an AST excluding their command entry; the native builder and runner
are inspected as source only.

## During-job result

`DURING_REVIEW.json` passes exact source, actual setup and evidence checks.
Its SHA256 is
`233f97d8760b1cf31b2278fce15eb5e0f58ec407763df60903cd0cdb683fb23d`.

Reversing only `bending_damping=.02` → `.002` reproduces the actual completed
mass-parent recipe text exactly, with identical AST. No other native setting,
pin binding, clock, source protection, topology guard, replay or save behavior
changes. The completed parent remains explicitly bound by its recipe, build,
freeze and actual candidate signature.

The actual setup is now present. All recorded fields match the mass-parent
setup except the new freeze signature and bending damping. The damping values
are the exact IEEE float32 encodings: `0.019999999552965164` and
`0.0020000000949949026`. Particle mass, mass scale 4, wind 2 with no noise,
eight pins, 1,413 vertices, complete binding clock, 120-step warmup and
600-step bound remain exact. An initial reviewer float64 expectation was
corrected before writing the receipt; `REVIEW_RUN_ERROR.txt` retains that
analysis-only error.

## Restored evidence guard

The baseline has 11 dependency roles. The new dispatch retains all ten
non-recipe dependency hashes, including the three arm-fit audit, coverage and
witness receipts omitted by the original mass dispatch. The baseline recipe
role is explicitly replaced by the verified mass derivation; it is not silently
dropped. The fold freeze has 16 bound dependency entries in total, all verified
against their current bytes.

The read-only guard rejects the three original negative recipe fixtures
(removed wind, changed damping, deleted mass guard), plus independent changed
gravity and binding-clock fixtures. In-memory simulated hash drift for each
of the three restored fit receipts is independently rejected. No fixture
changes a file. The historical omission from `MASS4_V1_FREEZE.json` remains
true; the corrected follow-up guard does not rewrite that evidence.

## Repetition after completion

Keep the during receipt unchanged. Once the actual completion record exists,
run this same read-only reviewer with a new receipt name:

```powershell
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B art/lord/varangian_base/cape_arms_r38/fold_recipe_review/review.py --stage after --output art/lord/varangian_base/cape_arms_r38/fold_recipe_review/AFTER_REVIEW.json
```

After-stage requires actual exit code 0 and the actual recorded setup. This
review certifies derivation/evidence semantics only. Saved actor preservation,
contacts, native motion, pixels and author acceptance remain separate checks.

## Completed-job supplement

The actual job completed with exit code 0 after 537.75 seconds.
`AFTER_REVIEW.json` passes the same immutable recipe/evidence checks; SHA256:
`f248f54c89b60880b2f18f7a335e259157ba6b71d06698dafcffdbb6da4bc4d1`.

`POST_COMPLETION_SUPPLEMENT.json` independently binds the completed candidate
`e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53`
and raw samples
`7008361136f0c5975f4727f6a64ee9afe861becd0c3fa51b7abbbaf1afdb632a`.
Its SHA256 is
`32d67345197f599695e6a09d4dc9fdfce089dd44b92b17e6d42b90af942c86f4`.
The read-only `post_completion.py` consumer is retained alongside it.

There are **481 actual contiguous native samples**, with the selected window
360–480 containing 121 samples. The configured 600-step bound does not imply
601 actual samples: the unchanged recipe stopped early at its existing cycle
criterion. Review positions are the exact raw slice, the actual binding clock
matches the recorded setup prefix, and all 481 oriented connectivity proofs
match the original input. Maximum original-pin error is 3.73e-9 m. The actual
source-actor phase receipt is byte-identical to the mass parent; it is source
evidence, not an independent audit of geometry in the saved Blender scene.

The actual 11.140 mm maximum / 1.706 mm RMS seam meets the existing selection
criterion. It remains an **open seam**, with no synthetic closure or filtering.
Those numbers do not establish natural cloth motion or acceptable pixels.
Saved actor geometry, equipped contact audit, visual review and user acceptance
remain pending outside this semantic supplement. No native arrays were modified
or duplicated onto disk by either reviewer.
