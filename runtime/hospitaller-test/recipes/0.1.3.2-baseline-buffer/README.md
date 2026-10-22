# Historical 0.1.3.2 buffer recipe

This source-only recipe preserves the installed 0.1.3 baseline behavior while
adding the reviewed single-buffer PNG correction and documented current SE
owner-field port. It leaves canonical 0.1.4 appearance and disposal work intact.
It is not a production build or an installation approval.

`recipe.json` pins 13 historical project leaves at
`6f87e43b1c3f5f6c686690d74cbd48f8a1693c24`, the exact reviewed patch,
and every resulting SHA-256. Six leaves change; the original `src/*.cs`
membership remains ten files. The buffer correction was reviewed against
`856748dc3c6b6a2011324bc67e59189e15a81b63`. The unchanged original net481
project is the future production build entry point.

From the repository root, replace the full commit argument with the commit
that contains this recipe. Use a fresh owned output directory:

```text
py -3 runtime/hospitaller-test/recipes/0.1.3.2-baseline-buffer/materialize.py --repo . --recipe-commit <full-recipe-commit> --out _work/hospitaller-0132-export
```

The script reads recipe, patch and fixture bytes from that commit. It uses a
copied child environment and an output-local `GIT_INDEX_FILE` for `read-tree`,
`apply --cached` and blob extraction. It does not check out files, build,
install, change HEAD, create a worktree or overwrite canonical source. It
removes its private index and requires the shared index bytes to remain equal.

The output map is `SOURCE_EXPORT.json`. Production leaves retain their
`runtime/hospitaller-test/` layout. `controls/BaselineAtlasControl.cs` is the
historical Atlas body with only its namespace adapted. The three portable
fixture files are under `fixture/`. The fixture project requires:

- `CandidateSource`: the exported `runtime/hospitaller-test` directory.
- `BaselineControlSource`: the exported `controls/BaselineAtlasControl.cs` file.

Resolve those arguments to absolute paths in a future bounded build process.
The executable takes one owned temporary-results directory argument. Reuse
the existing guarded build/run route, dependency caches and CLI home; force
both safe DOTNET defaults to false in its copied child environment. This note
does not authorize running those actions.

`qualification.json` summarizes the existing private actual-source execution:
1,065 assertions, candidate verified-buffer success and expected historical
control failure. Its raw receipts and first reader failure remain separate,
unchanged evidence. The fixture C# bytes are unchanged here; the project now
uses explicit portable source properties and has not been built in this form.
That narrow input-resolution/Csc/build/run qualification remains pending.

The source identity is the historical base **plus** the later recipe commit
and exact patch SHA. Derived exported leaves are not raw source blobs at the
recipe commit. A future production receipt must record this composition,
actual compiler inputs and the recipe commit as `SourceRevisionId`.

The recording decoder establishes managed read/hash/LoadImage argument identity,
private roots membership and Keep/order. It establishes no native decoder,
Unity lifetime, GPU, launch or performance result. Baseline partial-failure
ownership remains unchanged. Never install the recording fixture assembly.
