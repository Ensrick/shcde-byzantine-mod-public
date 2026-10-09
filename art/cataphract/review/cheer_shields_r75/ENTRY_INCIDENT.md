# Native library mapping failure, R75

The first native append failed before any candidate save: `KeyError: R72_00_00`. Blender replaces the strings in `dst.objects` with appended object handles on leaving its library context; assigning the original mutable name list to that field also mutates the list used for the later name/object mapping. The code and exact stderr/stdout are retained in `_work/entry_failure/`. Approved source files and game bytes were never changed.

Correction: retain requested names as an immutable tuple and give Blender a separate list. The actual native import records both the legacy missing-key result and the corrected mapping; full geometry and animation checks still follow. This fixes identification only, not action quality or attachment clearance.

The subsequent discovery read also requested `art/tools/contact_geometry.py`, which does not exist. Resolve the existing R71 helper through `rg`; do not invent a new untested contact checker.
