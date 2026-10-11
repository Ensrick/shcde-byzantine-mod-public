# R50 record verification correction

The installation passed before this bookkeeping issue. The first record pass
created commit d23459bca099b05de126c2905ce3101875f34643 and applied its owned
index rows, then repeatedly invoked `git ls-files --stage -z` while checking
each foreign entry. It had not reached the working-tree record merge.

The cause was an `entries()` call inside the per-entry generator. Its repeated
read-only index scans were stopped by terminating only this recording process
and its verified Git reader. The existing commit and index were retained.

The correction takes one fresh complete index snapshot and compares every
protected entry against that snapshot. The comparison and shared-index/row
merge rules are unchanged. Re-running the recorder is safe because all owned
record updates are idempotent. No game bytes or accepted source poses change.
