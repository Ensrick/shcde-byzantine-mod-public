# Diagnostic shell memory incident — 2026-10-19

A Codex-owned metadata command exhausted host memory during preparation of an offline Fire operation-count fixture. It was a diagnostic process, with no game or provider build. This incident does not establish a cause for the historical three-minute game startup and does not revise the recorded startup benchmarks.

The exact process was PID **78744**, parent **10776**, created **2026-10-19T14:55:09.1876820Z**. Its command SHA-256 was `dec2ac37643ba8b2e4e3c6f32e522e4db37dd3ebb15e12adb8470f804edd1c9e`. At termination Root recorded **68,041,560,064 bytes private memory** (68.0 GB), **20,713,918,464 bytes working set** (20.7 GB), and **1,013.8 CPU seconds**.

The source assigned PowerShell's reserved `$Host` variable. The assignment failed without terminating the script, leaving the automatic host object in a metadata argument array subsequently passed to `ConvertTo-Json`. The agent retained only the tool's output, discarded its session/completion metadata, and continued while that command remained running. These source and lifecycle defects are established; no heap profile was captured, so the precise internal allocation path remains unmeasured.

Root verified PID, parent, creation and command hash before terminating only that owned process (tool evidence `ab6e7e`), then verified its absence. Root reported **19.9 GiB free RAM afterward**. No other process was killed by this incident response. Earlier attribution of the pressure to the author's other game was unsupported.

The corrected plan remained byte-exact (`13e80d76…`), and all ten published packet artifacts plus six owned manifest entries matched their sealed hashes. No repair to those files was necessary. The private incident receipt is SHA-256 `38f20355632eb14e13bd0a48253d57d90a4c61bb186d058ee5ccbb4d32054f3e`.

Prevention requires task-specific variables, terminating error/serialization policies, primitive metadata DTOs, complete tool-result/session tracking and verified process closure. Metadata subprocesses must reuse the existing bounded operator. No new framework is required; native/game acceptance and performance improvements remain separate.

