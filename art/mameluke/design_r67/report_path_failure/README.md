Native report-path failure: full201 loop reached phase100, then stopped before
report/render because output H/medium lacked donor_samples.npz. Logs and recipe
are preserved. No finished-report claim is made from that failed run. Correction
freezes the exact selected NPZ in the scoped output before the check, verifies
its SHA against the actual input, and retains the old action/geometry gates.
Re-run the complete check; negative SHA mismatch must stop before report creation.
