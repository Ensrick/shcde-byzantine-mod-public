# Export controller interruption, October 10

The author correctly reported that no export process remained. R135 had completed
all108 banks. The serialized R137 digging controller then failed importing
`resources` because exec-based reuse did not inherit the original script directory.
After explicit module discovery, the actual renderer reproduced a second failure:
the approved receiving digging scene intentionally has no `Ground` preview object,
but the original provider dereferenced that optional object unconditionally.
Both raw failures and unchanged installed bytes are retained externally.

Correction: new scoped wrappers explicitly discover the pinned original modules
and hide Ground only if present. They neither create ground nor change source
geometry, hands, motions, timings, materials, production shadows or atlas slots.
Original providers/plans/audits stay intact. Fresh plans bind corrected wrappers
and require their own actual RED/GREEN facing audit, complete beauty/model masks,
shadows, clipping and packed-key checks. No author approval is inferred from them.

The earlier20GiB wait was a conservative controller threshold. It did not establish
that another chat needed to stop. No foreign process was stopped. The measured
R135 successor finished successfully; this separate interruption was a code defect.

Single-agent self-review. No live game test or installation yet. Preserve Sentinel
R80, authorized bow rotation, all dialogue and sound quarantine. Runtime promotion
still requires18 complete identical-coverage appearances and the guarded installer.
