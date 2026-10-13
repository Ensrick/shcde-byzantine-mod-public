# Rawhide native-good candidate

Status: **INSTALLED** as version 0.1.2 from a committed build; the author's in-game QA is pending. The 0.1.0 baseline receipt is `runtime/abi/receipts/20261011-181839.json`; the 0.1.2 receipt is recorded in the work log. This is an isolated first slice of `S-LIVESTOCK`; it does not enable pigs, sheep, Butchers or Hunter rawhide. Do not represent a successful compile or ABI check as working game behavior.

The installed game and Script Extender both define cowhides as native good 5 (`eGoods.STORED_COW_HIDES`). The native 25-entry goods category table maps that good to category 10, the same Stockpile category as wood, stone and iron. The native Tanner adds three good-5 units to its workshop after a cow; one is consumed by each vanilla leather cycle. We reuse this identity rather than borrowing another good or adding an unsafe 26th native array entry. `audit_native.py` generates `native_audit.json` from the installed native DLL; its SHA-256 and code-site RVAs are pinned. The plugin checks the named structure layout, enum ID, category entry and two Script Extender callback sites before it subscribes.

On a successful Tanner hide delivery, the candidate deposits two hides in the owner's Stockpile and removes exactly two from the workshop. If storage refuses the deposit, the three hides stay in the workshop and vanilla production proceeds. After a Tanner consumes its last local hide, the callback moves one stored hide into the workshop so the next vanilla cycle can proceed. This is immediate bookkeeping, **not yet the intended visible worker pickup trip**. Each move checks both sides and attempts to undo a partial transfer; a discrepancy disables further transfers for the session and logs an error. All mutation happens on the Script Extender's simulation callbacks under the existing engine lock. Multiplayer is excluded.

The plugin adds a temporary `Hide N` count to the existing Stockpile recruitment panel. Version 0.1.1 moved it to avoid overlapping Flour, and 0.1.2 leaves it blank whenever the local player ID is outside 1..8. This provides an observable first inventory check without editing shared Script Extender XAML or other mods. The nine-icon layout in `review/` is a visual mockup only; it is not installed and does not claim a matching stockpile world pile.

Offline checks: refresh the audit against `Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll`, run `dotnet build runtime/livestock/rawhide/Rawhide.csproj -c Release`, and run AbiCheck on the candidate against the installed dependency stack. The tested game must be closed for installation. Build and install from a committed export only, using `tools/abi/build_plugin_from_commit.py` and the guarded installer `tools/abi/install_abi_migration.py`; preserve its receipt and run whole-game AbiCheck after any write. Before deployment, recheck official Script Extender currency, the install lock/journal, and whether the user's game is running.

Author QA after installation:

1. Start a fresh singleplayer map, place a Stockpile, Dairy Farm and Tanner. Verify the game starts normally and existing goods still work.
2. After one cow is processed, check that the Stockpile panel says `Hide 2`, the Tanner continues making three leather suits total, and no leather/hide duplication occurs. Repeat with two Tanners and save/reload mid-batch.
3. With no Stockpile or a full Stockpile, verify the Tanner still makes three suits from a cow and the game does not lose hides.
4. Sell/demolish/capture a Stockpile, kill a Tanner, and load an old save; check no crash, negative stock or phantom hides. Check any stockpile world representation and report whether good 5 renders a pile.

The first unexpected transfer log or conservation failure blocks further deployment. Preserve `BepInEx/LogOutput.log` and the installed receipt before correction, per `FAILED_CHANGE_REVIEW.md`.
