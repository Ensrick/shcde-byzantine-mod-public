# Border Rider DDS owner

This 0.1.2 source project derives from the five BorderRiderActions source files at
commit `3f796398512596b4a1e601870a7e5715cfc0dade` under
`runtime/border-rider-actions/src`. ActionRouter and PreviewBridge retain those
exact source bytes. ArtBank, AssetContract and Plugin contain the reviewed DDS
transport, diagnostics, early ownership and version changes.

The source basis was selected after root reported a strict zero-difference parity
check between the unmodified 3f rebuild and the installed Border owner. That
historical result does not establish acceptance of this DDS build. This project
contains those five owner sources only; it adds no variant or heraldry feature.
The independent current `runtime/border-rider-actions` project remains unchanged.

The six DDS helper sources compile inside this owner from repository-local
defaults. Reviewed builds may explicitly override their source and reference
roots and must bind the exact reviewed files. SourceRevisionId is supplied by the
normal build for the actual resulting commit; the historical revision is not
forced into the new assembly. Build, installation and live acceptance are
separate gates.
