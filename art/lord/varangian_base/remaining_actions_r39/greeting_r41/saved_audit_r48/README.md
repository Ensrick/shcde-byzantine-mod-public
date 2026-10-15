# Saved-audit import shim, R48

The first greeting saved audit stopped during imports: core `audit_saved.py` imports core `run_saved_audit.py`, which requests `dispatch.free_memory`. The greeting `case_common` intentionally puts its cloth adapter first on `sys.path`; that adapter is also named `dispatch` and does not export `free_memory`. This is an import-name collision before any saved-geometry observation, not a model or cloth failure. Original failure evidence remains preserved at `D:/CodexArtWork/Lord_Greeting_R41/saved_cloth_audit_import_failure_v1/PRESERVED.json`, SHA `113bf78ad22ef8085bc7b9be44e546324f2b21793764fbd31763f35c0f7616e0`.

The new native shim explicitly loads the unchanged core `cloth_pipeline/dispatch.py` as `sys.modules['dispatch']`, verifies its path/function and keeps the exact cached greeting `contract` module. It then invokes the unchanged greeting `cloth/native_bootstrap.py` saved-audit entry. No model, cloth, source audit, old bootstrap, resource monitor, frozen case or output schema is edited.

The new host generates the exact previous greeting V8 dispatch source, adding only the new native command and extra orchestration hashes. Its freeze retains the original `files_sha256`; `orchestration_sha256` additionally binds this host, the new native shim and eleven exact original import/dispatch sources. Those hashes are checked before dispatch and after the original owned-handle monitor closes. The native shim also verifies the actual orchestration map before importing the core dispatch. Its host recipe must match the reviewed `--recipe-sha256`.

Resources stay unchanged:6GiB continuously for15seconds within300seconds, a fresh6GiB sample immediately before `Popen`, live2GiB reserve, CPU2, BelowNormal, original retained handle,1,500-second monitor wall bound and1,200-second native work/final-proof bound. All original saved actor/cloth, half-phase replay, full-shell contacts, static/source and completed-output gates remain required. No solve or scene save is performed by this observer.

## Launch after root review and exclusive grant

Use the bundled Python and a fresh output inside the existing `cloth_r1` case. The existing failed `saved_audit_v1_dispatch` is never reused.

```powershell
& $Py -B "$Art/saved_audit_r48/run_audit.py" --recipe-sha256 'dfd52eebfcb85ae94a3578a17fdac8aa9856d25d2d15ca5364b384f219919191' --solve-freeze 'D:/CodexArtWork/Lord_Greeting_R41/cloth_r1/dispatch_solve/SOLVE_FREEZE.json' --out 'D:/CodexArtWork/Lord_Greeting_R41/cloth_r1/saved_audit_r48_v1' --resource-grant $RootExclusiveGrant
```

Here `$Art` is `greeting_r41`. The original V8 job writes `saved_audit_r48_v1_dispatch/{FREEZE.json,STARTED.json,COMPLETED.json}`; the audit writes its original output format under `saved_audit_r48_v1`. Supply this actual successful audit directory to packet/media callers. Import-only regression success is not saved-audit, cloth, visual or author acceptance.

## Bounded regression

`test_import_chain.py --out <fresh-private-dir>` runs two no-window Python subprocesses without Blender: the actual old chain reproduces `free_memory` ImportError; preloading the core dispatch makes the same actual core import succeed with the original greeting contract identity. It also restores the generated host to the exact previous frozen adapter after removing just the two R48 additions, and refuses a changed host hash, contract or dispatch. The passing receipt is `D:/CodexArtWork/Lord_Greeting_R41/saved_audit_r48_import_checks_r2/REGRESSION.json`, SHA `8dfd74480cdef99ffa3f0d3bc2004a8c61383af10bc12103c80da8f64f4d72cf`. Initial fixture logs remain in `saved_audit_r48_import_checks_r1`; their negative-test exception handler was corrected from `AssertionError` to include the original contract's `ValueError`. Production code did not change between those fixture runs.
