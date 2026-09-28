# Lamellar inventory icon references

`extract_reference.py` reads the installed game's UI-MasterAtlas and its XAML
crop definitions. It extracts the Leather Armour and Heavy Armour normal and
hover sprites to ignored `reference_native/` for local visual comparison.
The game's source crops are **100 × 100 pixels**, displayed in the Armoury
panel at **50 pixels wide**. This script does not alter game files, and the
native reference pixels are not committed.

From the repository root, run `py -3 art/lamellar/extract_reference.py` after
the project's UnityPy dependencies are available. The native keys are
`UISprites I039`–`I042`; the Armoury bindings appear in `HUD_Buildings.xaml`
under `ArmouryShowLeatherArmour` and `ArmouryShowArmour`.

A Lamellar candidate should preserve this scale and visual weight. The actual
icon and its hover state are still open; an icon alone cannot create a new
armoury stock slot. See `runtime/economy/LAMELLAR_ROUTE.md`.
