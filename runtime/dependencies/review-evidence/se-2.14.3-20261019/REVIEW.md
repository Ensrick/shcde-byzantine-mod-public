# Official Script Extender 2.14.3: offline preparation

State: PROPOSED. Not approved or installed. The author approved 2.14.2; this
record does not extend that approval. The installed stack remains the reference
for the current DDS measurements.

The fresh [official release](https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/releases/v2.14.3)
was published on 2026-10-19 at 03:17 UTC, commit
`4014ca67c96974a5e6d697665baf5351cbfebde6`. The complete 60,308,634-byte archive
matches published SHA-256
`c271d8c934f243018b2c93821e42e8ac7943ba4c9f29c869c48860a72f21f56b`.
Independent signature and exact signed-file-set checks pass for all 237 BLAKE3
entries. Of 270 archive members, 261 are unchanged; all 87 bundled DLLs other
than the changed SE assembly are unchanged.

| Assembly | Exact SHA-256 |
|---|---|
| Installed SE 2.14.2 | `577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175` |
| Official candidate SE 2.14.3 | `5cb1c33be5463086505a17f5c48aaa357d733cfff7240e101c821f0e3c668498` |

Static compatibility checks on the current 32 installed assemblies find one
broken reference: MountedHybrid 0.1.4's diagnostic reads GameUnit.N000001C2.
The official API now names the same public UInt32 field
r_AttackingUnitGlobalId at offset 0x033C. Native size remains 0x490. GameUnit
also renames a UInt16 field at 0x02CC. GamePlayerResources renames one UInt32
field without changing its offset or size. GameTribe widens ten ranged-unit
IDs from UInt16 to UInt32, absorbing preceding unknown fields; its total size
and other offsets remain unchanged. These concrete layout changes were audited,
not inferred from successful linking.

All 370 candidate SE native patterns locate, 245 plugin native sites are
checked, the 11 SDK contracts pass and the existing 14 warnings remain.
The future assembled cohort still needs its own complete checks.

The maintained MountedHybrid 0.1.5 source correction uses the named field,
guards its exact type/offset/instance shape and requires SE 2.14.3 explicitly.
Its actual emitted-DLL minimum-dependency test rejects the old 0.1.4 artifact.
The final private 0.1.5 build passes 132 plain, 135 coexistence and 22 synthetic
native checks. A committed selected-stack build and combined bundle are still
required. Its single-plugin ABI has no errors, two existing shared-native
warnings and the known field-rename layout notice. Combat logic is unchanged.

Linking alone is insufficient: all five installed DDS helpers pin the exact
2.14.2 time-provider assembly, MVID, field tokens and method bodies. They newly
refuse the diagnostic time capability on 2.14.3. Refresh and qualify that
contract in the owning source and rebuild all affected helpers together.
Animals and APIShared Workshop cleanup already refuse 2.14.2 because of older
allowlists; these are separate preexisting failures, not new 2.14.3 regressions.
No promise of runtime activation follows from the offline compatibility gates.

Evidence is frozen under
`_work/bc7-dds-20261012/dds-followups-20261018-1/se-2.14.3-review/`:
`OFFLINE_REVIEW_PROPOSAL.json`, `semantic-contract-audit/TIME_METADATA_DELTA.json`
and `mounted-hybrid-candidate1/final-015-minse/FINAL_MINIMUM_HANDOFF_V2.json`.
Failed private-host/fixture attempts are retained alongside successful runs.

Before any update: finish the DDS semantic migration, rebase metadata to the
final DLL hashes/versions, build from committed exports, qualify the full
selected stack, obtain approval for this exact release and use the locked
updater with its complete dependent bundle and rollback. Do not install SE
first and leave incompatible dependents behind. No game launch is authorized
by this preparation.
## Candidate-target staging correction

The maintained MountedHybrid stage now obtains AbiCheck's actual default target
list and substitutes exactly the owned MountedHybrid preimage. The old command
used --env, which changes bindings while leaving the old DLL as a scan target.
An actual committed623 short-path run passed135 coexistence,132 plain and22
synthetic checks, then correctly failed that old whole gate on .4. Its earlier
Win32206 native-loader path-length failure is preserved separately.

Sixteen maintained policy tests pass. The actual proposed ABI entry passes all
32 targets with only .4 replaced by .5 and the other31 paths/hashes unchanged;
the unchanged-default RED report is retained. Independent source review is
5293ee3cdd6003f7583c8a016f627b69e771cd8f7f2b420f43028d213a8bc406.
This is source admission, not a completed committed stage. The stage now retains
production/checks MSBuild binlogs and builds checks once before its three modes.
The final committed short-path run and actual compiler-input readback remain
required, followed by the combined DDS/dependency gates and exact-release
approval. No source/ABI rule, installed plugin or game session was changed.
## Root controlled-trial selection (October20)

Root admits the exact existing seven-DLL/six-metadata bundle for review of a
coordinated official SE2.14.3 trial. The selected manifest is d97f730c04a4ed4958afd9e7d77ad6672c9aba5c4e98fa852aa39dc8ed97d6e8.
Fresh candidate/current-preimage hashes, all six GUID/version metadata pairs,
genuine source origins, seven assembly versions and the25 retained ABI members
match. Team Heraldry's absent metadata stays absent. Paths are ordinary and
the rollback parent shares the actual game volume.

| Replacement | Assembly version |
| --- | --- |
| ByzantineBorderRiderActions | 0.1.4.0 |
| ByzantineIconBearerController | 0.1.11.0 |
| ByzantineMountedHybrid | 0.1.5.0 |
| ByzantinePreview | 0.1.15.0 |
| ByzantineTeamHeraldry | 0.1.2.0 |
| ByzantineUnits | 0.1.74.0 |
| LandscapeThemes | 0.4.2.2 |

The five C1 provider compiler source is f98b53eb; Mounted source is d07baf29
and Landscape source is45d17476. Final metadata comes from f831f79c/9ff47cea
and the Mounted source commit. The unchanged actual candidate gate reports32
assemblies, zero errors,15 known warnings and all11 SDK checks passing.
The official archive is c271d8c934f243018b2c93821e42e8ac7943ba4c9f29c869c48860a72f21f56b;
fresh official currency still reports2.14.3 as latest, installed2.14.2 as outdated.

Use committed updater966657 with the complete dependent bundle, its fresh
official/candidate gates, shared lock, exact preimage checks, complete-cohort
rollback and final whole-native ABI. Its actual16+14 focused regressions and
the existing9-case rollback suite pass. User configs and the original reporter
setting stay protected. The concrete future argv, fresh backup/receipt paths
and Root decision are under _work/startup-resume-20261020-1/
COORDINATED_SELECTION_INTAKE.json and ROOT_CONTROLLED_SELECTION.json.

This is a new scoped controlled-install proposal. Candidate750c /2 and raw
PG2 FAIL656 remain unchanged; no ordinary DDS art-release admission is issued.
Excluded Selection Bar behavior, rejected Border artwork and sound quarantine
remain outside activation. Animals/APIShared's preexisting runtime refusals
remain open; offline linkage does not establish their activation or a stall fix.

Installation is pending the author's go for this exact2.14.3 release under
CONVENTIONS section4a. The earlier2.14.2 approval does not cover it. Start no
placement until the existing8GiB launch resource requirement is available,
then agent-verify the actual installed candidate silently with G0 and relevant
batch checks before author testing. Real native/time/rendering/gameplay,
loading/RAM improvements and author acceptance remain unverified.
