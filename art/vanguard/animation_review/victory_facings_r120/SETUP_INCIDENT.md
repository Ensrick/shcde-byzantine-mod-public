# Offline renderer import entrypoint

The first R120 render stopped before scene loading or output because importing
runtime/preview/tools/render_unit_sprites.py executes its unconditional main()
and parses the command line. Required --unit/--out/--blocks were absent. The
original source and R119 scene were not modified. Failure log is retained in
the external work root as vanguard-victory-facings-r120_failed_import.log.

The corrected script parses that exact source's AST and executes only its
render_collections function and Geometry class, with their required bpy/numpy
imports. It subclasses mesh selection to scope it to the active scene, keeping
the existing shadow projection/topology implementation. This avoids running
the production CLI or unit builder. No global production helper is changed.
Full facing outputs, bounds/pivot checks and source hash verification remain
required. This is a script setup failure, not game behavior evidence.
