"""Closed ordinary workload descriptors; these records grant no launch authority.

The resident2 default keeps its existing bank contract. Two explicitly selected
diagnostics share its retained-parent safety engine, but cannot inherit its bank
capability, resident window, Raw authority, or quality/phase credit. Descriptors
contain only fixed data and pure role validation; native ownership stays with the
existing lease, Supervisor and original outer Job owner.
"""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re

GIB = 1 << 30
WORKER = 'runtime/cataphract-fast-export-20261102/actor_same_film_probe.py'
REFERENCE_RELATIVE = ('_work/cataphract-fast-export-20261102/'
    'composition_quality_20261106T170803Z/numeric/left/p0_f2_core_scale_steel.cly')
REFERENCE_BYTES = 184255
REFERENCE_SHA = 'cb600377d075277b44d1f91a646f9f7a128014e26ebd95ce496e233036e8f8d1'

# Frozen JSON keeps each returned budget a detached value. The standard record
# is unchanged; the one opt-in tight role is not a generic threshold interface.
STANDARD_LIMITS_JSON = json.dumps(dict(innerJobBytes=6*GIB,outerJobBytes=15*GIB//2,outerProcessBytes=6*GIB,
    affinity=0x5000,cpuCount=2,workerSeconds=300,outerSeconds=360,
    startupPhysicalBytes=9*GIB,startupCommitBytes=47*GIB//4,liveFloorBytes=4*GIB,
    startupVramMiB=8192,liveVramMiB=2048,pulseSeconds=2,gpuQuerySeconds=1),sort_keys=True,separators=(',',':'))


def need(value, message):
    if not value:
        raise RuntimeError(message)


def exact(actual, expected):
    """JSON scalar types, key domain and ordered list contents all matter."""
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        return actual.keys() == expected.keys() and all(exact(actual[k], v) for k, v in expected.items())
    if type(expected) is list:
        return len(actual) == len(expected) and all(exact(a, b) for a, b in zip(actual, expected))
    return actual == expected


@dataclass(frozen=True)
class OrdinaryProfile:
    """Immutable known selector, serialized nested records cannot be mutated."""
    name: str
    selection_json: str
    qualification_json: str = ''
    films_json: str = ''
    memory_json: str = ''

    @property
    def depth14(self): return self.name in ('original-depth14', 'original-depth14-tight3',
        'original-depth14-original-only', 'original-depth14-current-only')
    @property
    def split_arm(self):
        if self.single_film_marker:
            return self.qualification['arm']
        if self.name == 'original-depth14-original-only': return 'original'
        if self.name == 'original-depth14-current-only': return 'current'
        return None
    @property
    def phase1_team(self): return self.name in (
        'phase1-team-4-original', 'phase1-team-4-current',
        'phase1-team-5-original', 'phase1-team-5-current')
    @property
    def single_film_marker(self):
        if self.phase1_team:
            return 'phase1Team'
        if self.name in ('phase2-coverage-original', 'phase2-coverage-current', 'phase2-coverage-warm-prefix',
                         'phase2-coverage-film-history'):
            return 'phase2Coverage'
        return None
    @property
    def tight_memory(self): return self.name == 'original-depth14-tight3'
    @property
    def memory_preset(self): return json.loads(self.memory_json) if self.memory_json else None
    @property
    def limits(self): return self.memory_preset['limits'] if self.tight_memory else json.loads(STANDARD_LIMITS_JSON)
    @property
    def resident_bytes(self): return self.memory_preset['estimatedResidentBytes'] if self.tight_memory else 4*GIB

    @property
    def diagnostic(self): return self.name not in ('resident2', 'resident3')
    @property
    def selection(self): return json.loads(self.selection_json)
    @property
    def resident_window(self):
        need(not self.diagnostic, 'A diagnostic has no resident bank window')
        selection = self.selection
        return dict(action=selection['action'], maxPhases=selection['maxPhases'])
    @property
    def qualification(self): return json.loads(self.qualification_json)
    @property
    def films(self): return json.loads(self.films_json)
    @property
    def cli(self): return '--ordinary-' + self.name
    @property
    def worker_cli(self): return '--keeper14' if self.name == 'keeper14' else None
    @property
    def arms(self):
        if self.split_arm is not None: return (self.split_arm,)
        if self.depth14: return ('original', 'current')
        return ('single',)
    @property
    def worker(self): return WORKER if self.diagnostic else 'runtime/cataphract-fast-export-20261102/action_export.py'
    @property
    def owner_field(self): return 'ordinaryDiagnosticOwner' if self.diagnostic else 'ordinaryResidentOwner'
    @property
    def owner_schema(self): return 'cat-ordinary-diagnostic-owner/1' if self.diagnostic else 'cat-ordinary-resident-owner/1'
    @property
    def scope_schema(self): return 'cat-ordinary-' + self.name + '-scope/1'
    @property
    def readiness_schema(self): return 'ordinary-diagnostic-readiness-result/1' if self.diagnostic else 'ordinary-resident-readiness-result/1'
    @property
    def output_cap(self): return 96 * (1 << 20) if self.diagnostic else GIB
    @property
    def control_cap(self): return 4 * (1 << 20) if self.diagnostic else 16 * (1 << 20)
    @property
    def protocol_prefix(self): return 'cat-ordinary-diagnostic-' if self.diagnostic else 'cat-ordinary-resident-'
    def protocol(self, suffix): return self.protocol_prefix + suffix + '/1'

    def validate_selection(self, scope):
        need(type(scope) is dict and scope.get('schema') == self.scope_schema
             and exact(scope.get('selection'), self.selection), 'Exact named ordinary workload required')

    def validate_hold(self, hold, scope, root):
        """Diagnostic-only contract, called at each original scope checkpoint."""
        self.validate_selection(scope)
        need(self.diagnostic, 'Diagnostic validation cannot replace resident bank validation')
        if self.split_arm is None or self.single_film_marker:
            need('originalDepth14Arm' not in hold, 'Paired/default roles cannot inherit a single-arm selection')
        else:
            need(hold.get('originalDepth14Arm') == self.split_arm,
                 'One exact separately closed depth arm required')
        if self.tight_memory:
            need(exact(scope.get('memoryPreset'), self.memory_preset)
                 and exact(hold.get('ordinaryMemoryPreset'), self.memory_preset),
                 'Exact explicit tight-memory record must bind Scope and HOLD')
        else:
            need('memoryPreset' not in scope and 'ordinaryMemoryPreset' not in hold,
                 'Standard workload cannot inherit the opt-in tight-memory preset')
        need(not any(k.lower().startswith('raw') for k in hold)
             and all(k not in hold for k in ('ordinaryResidentOwner', 'residentWindow',
                                              'originalFacingGroups', 'actionReadback')),
             'Diagnostic cannot inherit Raw or resident2 authority')
        need(hold.get(self.owner_field) == scope['owner']
             and exact(hold.get('qualificationScope'), self.qualification)
             and exact(hold.get('sameFilmScope'), self.films)
             and hold.get('cyclesConcurrentStatesFactor') == '0.25', 'Exact diagnostic owner and film scope required')
        if self.single_film_marker:
            self.validate_single_film_hold(hold)
            selected_gpu_scheduling(hold, scope)
            return
        need(all(key not in hold for key in ('phase1Team', 'phase2Coverage')),
             'Different diagnostic cannot inherit single-film authority')
        selected = 'keeper14' if self.name == 'keeper14' else 'originalDepth14'
        other = 'originalDepth14' if self.name == 'keeper14' else 'keeper14'
        need(hold.get(selected) is True and other not in hold and other + 'Reference' not in hold,
             'One diagnostic workload only; mixed diagnostic selectors refuse')
        reference = dict(path=str(Path(root) / REFERENCE_RELATIVE), bytes=REFERENCE_BYTES, sha256=REFERENCE_SHA)
        need(exact(hold.get(selected + 'Reference'), reference), 'Authenticated historical reference association required')
        selected_gpu_scheduling(hold, scope)

    def validate_single_film_hold(self, hold):
        marker = self.single_film_marker
        need(marker is not None and hold.get(marker) == self.name
             and all(key == marker or key not in hold for key in ('phase1Team', 'phase2Coverage'))
             and type(hold.get(self.owner_field)) is dict
             and hold[self.owner_field].get('schema') == self.owner_schema
             and exact(hold.get('qualificationScope'), self.qualification)
             and exact(hold.get('sameFilmScope'), self.films)
             and all(key not in hold for key in ('originalDepth14', 'originalDepth14Reference',
                 'originalDepth14Arm', 'keeper14', 'keeper14Reference', 'gpuScheduling',
                 'ordinaryResidentOwner', 'residentWindow', 'originalFacingGroups', 'actionReadback',
                 'ordinaryMemoryPreset'))
             and not any(key.lower().startswith('raw') for key in hold),
             'One exact ordinary phase 1 TEAM or phase 2 coverage film authority required')

    def worker_args(self, paths, source_ref, arm='single'):
        need(self.diagnostic, 'Resident argv belongs to FiniteBankCapability')
        need(arm in self.arms, 'Exact diagnostic sequence arm required')
        value = ('--source-ref', source_ref, '--out', str(paths['out']), '--scratch', str(paths['scratch']))
        if self.phase1_team:
            return value + ('--phase1-team', self.name)
        if self.single_film_marker == 'phase2Coverage':
            return value + ('--phase2-coverage', self.name)
        return value + ('--depth-arm', arm) if self.depth14 else value + (self.worker_cli,)

    def arm_paths(self, paths, arm):
        need(arm in self.arms, 'Exact workload arm required')
        if len(self.arms) == 1: return {key: Path(value) for key, value in paths.items()}
        return dict(out=Path(paths[arm+'Out']), scratch=Path(paths[arm+'Scratch']), python=Path(paths['python']))

    def arm_root(self, run, arm):
        need(arm in self.arms, 'Exact workload arm required')
        return Path(run) / 'arms' / arm if len(self.arms) > 1 else Path(run)

    def native_scratch_parent(self, paths, root):
        """The actor has two distinct scratch trees, both charged by the owner."""
        need(self.diagnostic, 'Resident scratch roots remain capability-owned')
        leaf = Path(paths['out']).parent.name
        need(re.fullmatch(r'actor_same_film_[0-9]{8}T[0-9]{6}Z', leaf) is not None,
             'Exact existing actor scratch namespace required')
        return Path(root) / '_work/cataphract-full-variants-20261028/fast_pilot_scratch' / leaf

    def validate_paths(self, paths, run, root, work, python, *, fresh):
        keys = ({'originalOut','originalScratch','currentOut','currentScratch','python'}
                if len(self.arms) > 1 else {'out','scratch','python'})
        need(self.diagnostic and type(paths) is dict and set(paths) == keys,
             'Diagnostic paths exclude bank/cache/artifact outputs')
        paths = {key: Path(value) for key, value in paths.items()}
        run = Path(run)
        need(run.is_absolute() and run.resolve() == run and run.parent == work
             and (not fresh or not run.exists()), 'Exact ordinary diagnostic owner leaf required')
        seen = set()
        for arm in self.arms:
            chosen = self.arm_paths(paths, arm);pilot = chosen['out'].parent
            native = self.native_scratch_parent(chosen, root)
            need(pilot.parent == self.arm_root(run, arm) and chosen['out'] == pilot / 'numeric'
                 and chosen['scratch'] == pilot / 'scratch' and chosen['python'] == python
                 and all(p.is_absolute() and p.resolve() == p for p in chosen.values())
                 and native.resolve() == native and all(p.drive.upper() == 'C:' for p in (run, native)),
                 'Exact unredirected diagnostic output and two-scratch layout required')
            need(native not in seen and (not fresh or not native.exists()),
                 'Preserve prior or aliased native scratch/failure evidence')
            seen.add(native)
        return paths

    def allocation_roots(self, run, paths, root):
        return ((run,) + tuple(self.native_scratch_parent(self.arm_paths(paths, arm), root) for arm in self.arms)
                if self.diagnostic else (run, paths['bank'], paths['scratch']))

    def validate_retirement(self, closure, renderer):
        """Before a later arm, require a positively held renderer and full EMPTY.

        The maintained helper supplies exact identity/exit waits and checked
        proof-handle closure. A never-bound historical PID receives no credit.
        A fresh zero current Job census alone cannot substitute for the actual
        renderer's successful terminal identity proof.
        """
        need(self.diagnostic and closure.get('proofHandlesClosed') is True
             and closure.get('processHandleSignalled') is True and closure.get('jobMembersAbsent') is True,
             'Checked arm handle retirement required')
        held = any(row.get('identity') == renderer and row.get('identityExact') is True
                   and row.get('signaled') is True and row.get('exitCode') == 0
                   for row in closure.get('exactMemberExits', ()))
        history = closure.get('retiredBeforeJobClose', {})
        archived = (history.get('exactPriorMembership') is True
                    and history.get('positiveTerminalIdentityAndExit') is True
                    and history.get('checkedProofHandlesClosed') is True
                    and [renderer['pid'], renderer['creationFileTime'], 0] in history.get('records', ()))
        snapshot = closure.get('emptyJobSnapshot', {})
        # Full raw-census validation is already enforced by members.finish. This
        # check consumes its exact decoded row, not another native query.
        need(held or archived, 'Successful renderer must have exact terminal proof')
        need(snapshot.get('querySucceeded') is True and snapshot.get('win32Error') == 0
             and snapshot.get('assigned') == 0 and snapshot.get('count') == 0
             and snapshot.get('decodedTruncated') is False and snapshot.get('decodedPids') == [],
             'Fresh complete EMPTY arm census required')


def _frozen(name, selection, qualification=None, films=None, *, memory=None):
    encode = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return OrdinaryProfile(name, encode(selection), '' if qualification is None else encode(qualification),
                           '' if films is None else encode(films), '' if memory is None else encode(memory))


RESIDENT2 = _frozen('resident2', dict(action='lance_walk', maxPhases=2, originalFacingGroups=True, actionReadback=True))
RESIDENT3 = _frozen('resident3', dict(RESIDENT2.selection, maxPhases=3))
KEEPER14 = _frozen('keeper14', dict(workload='keeper14', renderJobs=6),
    dict(schema='cat-original-keeper14-control/1', action='lance_walk', sourceFrame=0, facings=[2,3,2],
         groupIndex=0, contexts=14, width=1536, maximumFilmPixels=2097152, renderJobs=6, keepersPerMesh=2,
         fullPhase=False, qualityCredit=False),
    dict(action='lance_walk', phase=0, maximumContexts=14, renderJobs=6,
         labels=['C_A','C_B','C_A2','K_A','K_B','K_A2'], facings=[2,3,2,2,3,2], samples=64, scale=2, keepersPerMesh=2))
ORIGINAL_DEPTH14 = _frozen('original-depth14', dict(workload='original-depth14', renderJobs=4, arms=['original','current']),
    dict(schema='cat-original-depth14-control/1', action='lance_walk', sourceFrame=0, facing=2,
         groupIndex=0, contexts=14, width=1536, height=765, maximumFilmPixels=2097152,
         target='core_scale_steel', targetNativeXY=[437,316], samples=64, seed=0, scale=2,
         renderJobs=4, fullPhase=False, qualityCredit=False),
    dict(action='lance_walk', phase=0, target='core_scale_steel', targetNativeXY=[437,316],
         maximumContexts=14, renderJobs=4, labels=['O','O2','C','C2'], samples=64, seed=0, scale=2,
         processArms=['original','current'], sequential=True, sharedWorkerSeconds=300, sharedWholeSeconds=360))

# No external descriptor registration or arbitrary strategy/code is accepted.
_tight_limits = dict(json.loads(STANDARD_LIMITS_JSON), innerJobBytes=11*GIB//4,
    outerJobBytes=3*GIB, outerProcessBytes=11*GIB//4,
    startupPhysicalBytes=31*GIB//4, startupCommitBytes=29*GIB//4)
ORIGINAL_DEPTH14_TIGHT3 = _frozen('original-depth14-tight3',
    dict(workload='original-depth14', renderJobs=4, arms=['original','current'], memoryPreset='tight3'),
    ORIGINAL_DEPTH14.qualification, ORIGINAL_DEPTH14.films,
    memory=dict(schema='cat-ordinary-original-depth14-tight-memory/1',name='tight3',
        limits=_tight_limits,estimatedResidentBytes=7*GIB//2))
del _tight_limits
# Each selector is a separate finite invocation, not a restart of the paired
# budget. A closed original receipt is data only; it grants no later START.
def _single_depth_arm(arm):
    return _frozen('original-depth14-' + arm + '-only',
        dict(workload='original-depth14', renderJobs=2, arms=[arm]),
        dict(ORIGINAL_DEPTH14.qualification, schema='cat-original-depth14-arm-control/1', renderJobs=2, arm=arm),
        dict(ORIGINAL_DEPTH14.films, renderJobs=2, labels=['O','O2'] if arm == 'original' else ['C','C2'], processArms=[arm]))

ORIGINAL_DEPTH14_ORIGINAL_ONLY = _single_depth_arm('original')
ORIGINAL_DEPTH14_CURRENT_ONLY = _single_depth_arm('current')


# The root verifier loads this file by its absolute pin under Python -I.
# Keep its scope data independent of the renderer's import search path.
PHASE1_TEAM_FILMS = (
    ('shield_10_black__face_4', 4, 1, (1536, 243), (382, 321)),
    ('shield_15_black__face_5', 5, 2, (1536, 328), (332, 316)),
)


def _phase1_team_roles():
    for entry, facing, group, (width, height), site in PHASE1_TEAM_FILMS:
        for arm in ('original', 'current'):
            name = f'phase1-team-{facing}-{arm}'
            film = dict(action='lance_walk', phase=1, target=entry, maximumContexts=30,
                        renderJobs=1, samples=64, seed=0, scale=2, processArms=[arm])
            yield _frozen(name, dict(workload='phase1-team', renderJobs=1, arms=[arm], target=entry),
                dict(schema='cat-phase1-team-film/1', action='lance_walk', sourceFrame=1,
                     facing=facing, groupIndex=group, contexts=30, width=width, height=height,
                     target=entry, targetNativeXY=list(site), samples=64, seed=0, scale=2,
                     renderJobs=1, arm=arm, fullPhase=False, qualityCredit=False), film)


PHASE1_TEAM_ROLES = tuple(_phase1_team_roles())
PHASE2_COVERAGE_ROLES = tuple(_frozen(f'phase2-coverage-{arm}',
    dict(workload='phase2-coverage', renderJobs=1, arms=[arm], target='core_lamellar_steel__face_6'),
    dict(schema='cat-phase2-coverage-film/1', action='lance_walk', sourceFrame=2, facing=6,
         groupIndex=0, contexts=14, width=1536, height=1034, target='core_lamellar_steel__face_6',
         samples=64, seed=0, scale=2, renderJobs=1, arm=arm, fullPhase=False, qualityCredit=False),
    dict(action='lance_walk', phase=2, target='core_lamellar_steel__face_6', maximumContexts=14,
         renderJobs=1, samples=64, seed=0, scale=2, processArms=[arm]))
    for arm in ('original', 'current'))
PHASE2_PREFIX = (
    (0, 6, 0, 1035, 14), (0, 7, 2, 243, 30),
    (1, 6, 0, 1039, 14), (1, 7, 2, 242, 30),
    (2, 0, 0, 796, 14), (2, 1, 0, 918, 14), (2, 2, 0, 782, 14),
    (2, 3, 0, 489, 14), (2, 4, 0, 520, 14), (2, 5, 0, 818, 14),
    (2, 6, 0, 1034, 14),
)
PHASE2_WARM_PREFIX = _frozen('phase2-coverage-warm-prefix',
    dict(workload='phase2-coverage-warm-prefix', renderJobs=len(PHASE2_PREFIX), arms=['warm-prefix'],
         target='core_lamellar_steel__face_6'),
    dict(PHASE2_COVERAGE_ROLES[1].qualification, schema='cat-phase2-coverage-warm-prefix/1',
         arm='warm-prefix', prefix=PHASE2_PREFIX, renderJobs=len(PHASE2_PREFIX)),
    dict(PHASE2_COVERAGE_ROLES[1].films, maximumContexts=30, processArms=['warm-prefix'],
         renderJobs=len(PHASE2_PREFIX), prefix=PHASE2_PREFIX))
PHASE2_EARLY_FILM_HEIGHTS = (
    (794, 904, 765, 483, 510, 806, 1035, 721, 206, 261, 270, 289, 242, 309, 302, 285,
     218, 274, 290, 245, 253, 326, 334, 243),
    (796, 915, 777, 489, 518, 816, 1039, 724, 206, 260, 272, 291, 243, 309, 298, 283,
     218, 276, 290, 247, 254, 328, 332, 242),
)
PHASE2_FILM_HISTORY = tuple(
    (frame, index % 8, index // 8, height, 14 if index < 8 else 30)
    for frame, heights in enumerate(PHASE2_EARLY_FILM_HEIGHTS)
    for index, height in enumerate(heights)
) + PHASE2_PREFIX[4:]
PHASE2_HISTORY_ROLE = _frozen('phase2-coverage-film-history',
    dict(PHASE2_WARM_PREFIX.selection, workload='phase2-coverage-film-history',
         renderJobs=len(PHASE2_FILM_HISTORY), arms=['film-history']),
    dict(PHASE2_WARM_PREFIX.qualification, schema='cat-phase2-coverage-film-history/1',
         arm='film-history', prefix=PHASE2_FILM_HISTORY, renderJobs=len(PHASE2_FILM_HISTORY)),
    dict(PHASE2_WARM_PREFIX.films, processArms=['film-history'],
         prefix=PHASE2_FILM_HISTORY, renderJobs=len(PHASE2_FILM_HISTORY)))
PROFILES = (RESIDENT2, RESIDENT3, KEEPER14, ORIGINAL_DEPTH14, ORIGINAL_DEPTH14_TIGHT3,
            ORIGINAL_DEPTH14_ORIGINAL_ONLY, ORIGINAL_DEPTH14_CURRENT_ONLY, *PHASE1_TEAM_ROLES, *PHASE2_COVERAGE_ROLES,
            PHASE2_WARM_PREFIX, PHASE2_HISTORY_ROLE)


def phase1_profile_for_actor(hold, selector):
    selected = next((profile for profile in PHASE1_TEAM_ROLES if profile.name == selector), None)
    need(selected is not None, 'Unknown ordinary phase 1 TEAM film')
    selected.validate_single_film_hold(hold)
    return selected


def phase2_profile_for_actor(hold, selector):
    selected = next((profile for profile in (*PHASE2_COVERAGE_ROLES, PHASE2_WARM_PREFIX, PHASE2_HISTORY_ROLE)
                     if profile.name == selector), None)
    need(selected is not None, 'Unknown ordinary phase 2 coverage film')
    selected.validate_single_film_hold(hold)
    return selected


def depth_profile_for_actor(hold, depth_arm):
    """Only fixed standard two-film roles may use the explicit arm marker.

    No marker preserves the paired actor scope. This pure selector grants no
    parent/Job authority; the ordinary lease still validates the full scope.
    """
    need(depth_arm in ('original','current'), 'One known depth arm required')
    if 'originalDepth14Arm' not in hold:
        return ORIGINAL_DEPTH14
    profile = (ORIGINAL_DEPTH14_ORIGINAL_ONLY if hold.get('originalDepth14Arm') == 'original' else
               ORIGINAL_DEPTH14_CURRENT_ONLY if hold.get('originalDepth14Arm') == 'current' else None)
    need(profile is not None and depth_arm == profile.split_arm
         and hold.get('originalDepth14') is True and type(hold.get('ordinaryDiagnosticOwner')) is dict
         and hold['ordinaryDiagnosticOwner'].get('schema') == profile.owner_schema
         and not any(key.lower().startswith('raw') for key in hold)
         and not any(key in hold for key in ('ordinaryMemoryPreset','keeper14','ordinaryResidentOwner','residentWindow'))
         and exact(hold.get('qualificationScope'),profile.qualification)
         and exact(hold.get('sameFilmScope'),profile.films), 'Exact standard single-arm depth scope required')
    return profile

# This is one closed scheduling experiment, not a utilization or budget knob.
# The default strict entry policy remains in the existing actor. Returning a
# detached record prevents a caller from mutating the policy used for validation.
_IDLE_GPU_ENTRY_JSON = json.dumps(dict(mode='owned-idle',maximumWaitSeconds=20,intervalSeconds=1,
    maximumQuerySeconds=1,cooperativeCheckSeconds=.25,minimumFreeMiB=8192,
    consecutivePassesAfterDefer=2,requiredPriorityClass=0),sort_keys=True,separators=(',',':'))
IDLE_GPU_ENTRY_WAIT_POLICY = json.loads(_IDLE_GPU_ENTRY_JSON)


def selected_gpu_scheduling(hold, scope=None):
    """Return the exact opt-in selection; this pure check grants no authority.

    Only the standard paired or fixed single-arm depth diagnostics may opt in. Scope and HOLD must
    agree, and the committed source closure must contain the selected helper.
    Legacy BelowNormal1 and absent scheduling retain their existing behavior;
    neither a prelaunch selection nor a serialized proof verifies a GPU class.
    The owners still set/query their retained child and the actor queries itself.
    """
    need(type(hold) is dict and (scope is None or type(scope) is dict), 'Scheduling records must be objects')
    selected=hold.get('gpuScheduling')
    scoped=scope is not None and any(key in scope for key in ('gpuScheduling','gpuEntryWait'))
    idle=(type(selected) is dict and selected.get('priorityClass') == 0
          or type(hold.get('gpuEntryWait')) is dict and hold['gpuEntryWait'].get('mode') == 'owned-idle')
    if not scoped and not idle:
        return None
    policy=json.loads(_IDLE_GPU_ENTRY_JSON)
    need(type(selected) is dict and set(selected)=={'schema','priorityClass','helperSha256'}
         and selected.get('schema')=='cat-owned-gpu-scheduling/1'
         and type(selected.get('priorityClass')) is int and selected['priorityClass']==0
         and type(selected.get('helperSha256')) is str
         and re.fullmatch('[0-9a-f]{64}',selected['helperSha256']) is not None,
         'Exact owned Idle GPU selection required')
    need(exact(hold.get('gpuEntryWait'),policy), 'Idle scheduling requires its exact paired entry policy')
    depth_profile=depth_profile_for_actor(hold,hold.get('originalDepth14Arm','original'))
    need(hold.get('originalDepth14') is True and type(hold.get('ordinaryDiagnosticOwner')) is dict
         and hold['ordinaryDiagnosticOwner'].get('schema')==depth_profile.owner_schema
         and not any(key.lower().startswith('raw') for key in hold)
         and not any(key in hold for key in ('ordinaryMemoryPreset','keeper14','ordinaryResidentOwner','residentWindow'))
         and exact(hold.get('qualificationScope'),depth_profile.qualification)
         and exact(hold.get('sameFilmScope'),depth_profile.films)
         and hold.get('cyclesConcurrentStatesFactor')=='0.25',
         'Idle scheduling is limited to the standard ordinary original-depth14 role')
    if scope is not None:
        need(profile_for_scope(scope) is depth_profile and 'memoryPreset' not in scope
             and exact(scope.get('gpuScheduling'),selected) and exact(scope.get('gpuEntryWait'),policy),
             'Scope and HOLD must bind the same explicit Idle selection and policy')
        helpers=[row for row in scope.get('sourcePins',()) if type(row) is dict
                 and Path(row.get('path','')).name=='gpu_process_priority.py']
        need(len(helpers)==1 and helpers[0].get('sha256')==selected['helperSha256'],
             'Selected GPU helper must belong to the exact source closure')
    return dict(selected)


def validate_gpu_scheduling_proof(bundle, selection, renderer, scope_pin, now):
    """Join an observation to this lease; serialized handles grant no ownership.

    The owners independently query retained handles. This check only binds the
    resulting observation into the existing nonce/request/START file protocol.
    Worker code additionally compares its own creation identity and queries itself.
    """
    need(type(bundle) is dict and set(bundle)=={'selection','proof'}
         and exact(bundle.get('selection'),selection), 'Matching explicit GPU scheduling observation required')
    proof=bundle['proof'];identity=proof.get('identity') if type(proof) is dict else None
    need(type(identity) is dict and set(identity)=={'pid','creation_filetime','live'}
         and type(identity.get('pid')) is int and identity['pid']>0
         and type(identity.get('creation_filetime')) is int and identity['creation_filetime']>0
         and identity.get('live') is True
         and exact(dict(pid=identity['pid'],creationFileTime=identity['creation_filetime']),renderer)
         and proof.get('schema')=='cat-owned-process-gpu-priority/1'
         and type(proof.get('pid')) is int and proof['pid']==identity['pid']
         and type(proof.get('priority_class')) is int and proof['priority_class']==0
         and exact(proof.get('scope'),scope_pin)
         and type(proof.get('measuredAt')) in (int,float) and math.isfinite(proof['measuredAt'])
         and type(now) in (int,float) and math.isfinite(now) and 0<=now-proof['measuredAt']<=1,
         'Fresh exact same-renderer Idle observation required')
    return bundle


def memory_profile_for_actor(hold, *, depth_arm=None):
    """Select only the explicit paired diagnostic budget; never a cap knob.

    No marker preserves every existing actor role. A present marker must be the
    entire immutable record and can select only the original/current depth arms.
    The worker still proves the assigned kernel cap and every original input.
    """
    need(depth_arm in (None,'original','current'), 'Known actor arm required')
    if 'ordinaryMemoryPreset' not in hold:
        return None
    profile = ORIGINAL_DEPTH14_TIGHT3
    need(depth_arm in profile.arms and hold.get('originalDepth14') is True
         and type(hold.get('ordinaryDiagnosticOwner')) is dict
         and hold['ordinaryDiagnosticOwner'].get('schema') == profile.owner_schema
         and 'keeper14' not in hold and 'ordinaryResidentOwner' not in hold
         and 'residentWindow' not in hold and not any(k.lower().startswith('raw') for k in hold)
         and exact(hold.get('ordinaryMemoryPreset'),profile.memory_preset),
         'One exact explicit original-depth14 tight-memory actor budget required')
    return profile


def profile_for_scope(scope):
    need(type(scope) is dict, 'Ordinary scope must be an object')
    selected = next((p for p in PROFILES if scope.get('schema') == p.scope_schema), None)
    need(selected is not None, 'Unknown ordinary workload scope')
    selected.validate_selection(scope)
    return selected


def profile_for_cli(selector):
    selected = next((p for p in PROFILES if selector == p.cli), None)
    need(selected is not None, 'Unknown ordinary workload selector')
    return selected
