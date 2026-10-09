# Offline WAV packaging failure caught before installation

Sol self-review, October 8, 2026. No game files were changed by this failure.

Voice source commit `5f6a350a03` used the row-owned commit helper for nine WAV
masters and nine decoded raw sources. The working files retained the correct
hashes, but all eighteen committed blobs differed from the pinned voice
replacement manifest. The helper unconditionally converted CRLF byte pairs to
LF before passing whole-file bytes to Git. Such pairs occur inside signed16
PCM samples; the conversion shortened and corrupted binary recordings. Its
temporary preview used the same text-only conversion, so it did not catch this.

The source-export hash check is the installation boundary: these blobs cannot
pass the full179-master/pinned-raw checks. They were detected while checking
the source commit and were never built into or installed as a live voice bank.
The original installed banks and the correct working WAVs remained available.
The bad commit is retained as evidence; repair uses a new commit.

The existing rowcommitter test exercised only text. New tests run the actual
tool in an isolated Git repository with a valid WAV whose PCM contains CRLF,
an explicitly `-text` opaque file containing CRLF without NUL, and other
owners' staged/unstaged ledger changes. The old tool fails binary preservation
in HEAD/index and opaque-file preservation. Two additional tests reproduce the
existing multiline-LF replacement failure on a CRLF ledger: five RED checks.

The correction respects Git's explicit `-text` attribute and its initial-NUL
binary heuristic; only text is normalized. The local preview helper uses the
same rule. Multiline replacement strings adapt to the ledger's current line
endings. The existing owner-isolation and missing-anchor tests remain required.

The repair commits the eighteen correct WAV byte streams, then verifies their
committed hashes against the pinned manifest before rebuilding. The subsequent
committed export must pass all179 PCM matches, protected170 hashes, nine exact
raw/gain reproductions and production C# voice checks before deployment. The
guarded installer still owns the game-closed, hash, lock, backup, protected-file
and whole-install ABI gates. This incident does not establish in-game voice
triggering or repair the separate Skirmish placement issue.
