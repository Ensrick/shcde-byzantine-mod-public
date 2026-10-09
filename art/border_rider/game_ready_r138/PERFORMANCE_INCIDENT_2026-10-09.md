# R138 overnight failure and excessive work

Author report: “It's been an entire night. This typically takes most agents
about 10 to 30 minutes. Something is wrong, you need to figure out what.”
“The icon bearer took like 15 minutes.” Owner/reviewer: Sol, self-audit.

Observed failure: export PID35168 ended at standing_aim_3 finishing with code120.
Sixteen actions were packed and seventeen had complete raw receipts. No worker
was alive the next day. D:, which held the scratch junction and worker logs,
reported zero free bytes. The last finished mask, 031_2_lower_m.png, is empty;
the action lacks a finished receipt. The empty log cannot establish the original
exception text. Disk exhaustion is the strongly supported cause; code120 alone
would not establish it. Original progress, lock receipt, logs and partial files
remain preserved, with the interrupted output renamed before recovery.

Independent performance defect: run_export.py reused raw receipts but always
ran finishing and packing again, including already-complete actions. Its restart
spent 4669seconds (77.8minutes) before the first unfinished shooting block.
It also lacked a free-space preflight and live stage/worker timing. Earlier status
reports observed a live process but did not monitor its later terminal failure.
The previous “two more hours” estimate was therefore not fulfilled.

The base export is 9640 facing/phase records and38560 render calls:64-sample
beauty and1-sample ID for both horse and upper rider. The compared Icon Bearer
R20 FINAL.json records8samples for its two64-phase/eight-facing attacks.
Those are different workloads; the larger mounted aim bank does not excuse
reprocessing, storage failure or the unobserved overnight stop.

Correction, preserving source approvals and all rendered pixels:

- Move only this task's7021876602bytes/67211files to C: using checked absolute
  paths and native file moves. Retain empty source directories and old junction.
  The task had approximately77GB free after migration. No other art is removed.
- Verify raw, finished and packed receipt chains, recognized finisher hashes,
  counts and packed page/mask/table hashes. Skip complete actions entirely.
  Reuse the seventeenth complete raw action; archive its failed finishing output.
- Add atomic progress with stage/worker PID, timing, space reserves, unbuffered
  writer logs, direct hidden Blender workers, own-worker timeouts and bounded
  failure reporting. Worker logs now share the checked scratch volume.
- Convert projected shadow vertices to Python once instead of three times for
  each triangle. Keep the identical Pillow triangle union and Lanczos filter.
  All120 real geometry cases across five action families, three phases and eight
  facings are byte-identical:74.94seconds original,37.89seconds candidate,
  measured1.98x faster. No silhouette, light, mask or body pixel change.
- Pin the unchanged production render helpers in addition to local scripts.

Regression coverage: actual packed validator accepts an intact fixture and
refuses a corrupt page. Free-space preflight refuses zero available bytes.
Real-geometry shadow comparison passes all120cases. Full retained atlas/input
checks and actual resume-plan evidence precede restart. Existing atlas receipts
remain historical outputs of their original finisher, never relabeled.

A separate8/16/64sample probe measures the sampling cost before any quality
change. Its first attempt failed from a probe-local name collision, before a
production render; source/logs are retained under _work/benchmark/failed_probe_1.
The probe now executes the exporter in an isolated namespace. Production remains
at64samples unless actual evidence warrants a separately recorded change.

Measured follow-up: warmed per-pass averages were0.277seconds at8samples,
0.226at16 and0.262at64; changing render state dominates this short GPU probe.
Eight-sample opaque RGB differed by6.11/255 on average in the shown pose;
sixteen samples differed by4.13/255. Keep64; lowering quality would not provide
the claimed8x wall-clock saving. A separate pass-major prototype preserved all36
images and9shadow arrays exactly, but took12.8seconds for9frame records and did
not establish a speed benefit over the current renderer. It is retained as a
benchmark only and is not the production export path.

Actual recovery: hash/receipt verification skipped all16complete actions in
4.389seconds. The interrupted seventeenth action reused its raw renders,
finished in120.09seconds and packed in5.02seconds with exit0. The corrected job
then advanced to standing_aim_4. PERFORMANCE_CHECKS.json records these facts;
subsequent counts belong to the live progress/terminal receipt, not this snapshot.

State: offline recovery/candidate only. No source model, cloth bake, runtime,
game install or desktop changes. Full base bank, variants, native routing and
author in-game acceptance remain open. Machine evidence is in ignored _work;
completion must be recorded from terminal receipts, not elapsed time.
