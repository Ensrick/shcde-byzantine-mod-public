# Repository instructions

@AGENTS.md

Read and follow [AGENTS.md](AGENTS.md), starting with its **Non-negotiables** table. For art work it
directs you to the shared AI modeling and animation procedures in `art/`. The user gives
ordinary-language direction; you supply the technical interpretation and checks. Use the same
process and evidence standards as other agents working in this repository.

For any animation request, use [the executable animation runbook](art/reference_workflow/RUNBOOK.md).
The local workbench supplies source discovery, action-specific current-file routes,
fixed-camera reference renders and whole-action/contact inspection. Use those tools
and the installed human-authored clips; the author should only need to describe
the desired correction. Keep original, raw retarget and edited candidate evidence
separate, preserve approved details, and finish a complete reviewable action rather
than returning a research plan. Numerical checks do not replace visual inspection.

## For Claude Code sessions specifically

- **Before any runtime or install work** read [CONVENTIONS.md](CONVENTIONS.md) section 4,
  [DEPENDENCY_MAINTENANCE.md](DEPENDENCY_MAINTENANCE.md) and [tools/abi/README.md](tools/abi/README.md).
  "It stopped working in game" triage starts with
  `dotnet tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll --game <game> --native` and the
  `ABI guard:` line in `BepInEx/LogOutput.log`; preserve that log before anything else.
- **Other sessions are live.** About a dozen ChatGPT Codex chats (Sol/Astra) may be working at the
  same time; `~/.codex/sessions/**/rollout-*.jsonl` shows what each is doing (names in
  `~/.codex/session_index.jsonl`). Never install a plugin another session is mid-way through
  installing; read its WORK_LOG.md claim first.
- **Committing in the shared checkout:** pathspec commits for your own files; for shared ledgers or
  whenever `git status` shows other sessions' staged files, `tools/git/rowcommit.py`
  (CONVENTIONS.md section 1). On Windows, write files from Python in binary mode or with
  `newline=''`; text mode turns `\r\n` into `\r\r\n`.
- Incidents and their records: [docs/incidents/](docs/incidents/).
