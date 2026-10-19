<!-- byzantine-defect: FWP-D3-01 -->
# Hoplite ladder route: current-session multiplayer guard

State: PROPOSED source correction; not installed or accepted.

Installation happens before a map is loaded, so its original multiplayer check
could not protect a later multiplayer session. The correction queries the public
network API at each permission, climb, path-update and private-art entry. Unknown
mode keeps native behavior. Permission and climb callbacks forward to the native
routine exactly once. Teardown restores unit state only in a known singleplayer
session and releases both detours even when restoration fails.

The route retains its existing class and responsibilities. A single private
mode-query helper centralizes the fail-closed policy; it adds no network framework
or alternate climbing implementation. A failed detour removal retains callback
roots, and diagnostic failures cannot prevent the other release attempt.

Offline evidence is under
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/ladder-multiplayer/revision2/`.
The actual original route fails 27 of the 71 focused checks. Revision 2 passes
all 71 and the unchanged singleplayer fixture's 62 reported checks. The maintained
canonical project reports 134 passes: those 62, the 71 focused checks, and one
integration summary. These are reported checks, not 134 independent scenarios.
See `HANDOFF_REVISION2.json`, `INDEPENDENT_FINAL_REVIEW.json` and the
`canonical-maintained-project-green` run.

The standalone fixture executes captured native routines and PolyHook with
explicit managed network, identity and notification doubles. It does not start
the game. Qualification binds the installed SE 2.14.2 hash beginning `577f9aab`;
the newly released 2.14.3 needs separate qualification before promotion.

This proves entry-time refusal and native forwarding under the exercised modes.
It does not prove an atomic transition during an already-running callback,
two-client lockstep, map-load cleanup, active-climb visuals, cursor/pathfinding,
wall destruction or author acceptance. Singleplayer ladder review remains open.
The existing G4 deployment freeze and author testing hold remain in force.
