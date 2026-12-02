"""Runner-owned reversible file overlay for one Issue 71 profile comparison."""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat

CONFIGS = frozenset("BepInEx/config/" + n + ".cfg" for n in (
    "ByzantineCataphractTest", "ByzantinePreview", "ByzantineUnits"))
ADDONS = {"SerpsMods_Serp": 35, "ShcdeRigHookChainProbe": 2}
RUN_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,71}\Z")
MAX_FILE = 4 << 20
BYTE_EQUIVALENCE = "s5-c-profile-trial-selection/1"
EXTRAS_ONLY = "issue71-d-extras-first500-selection/1"


class TrialError(RuntimeError):
    pass


def need(condition, text):
    if not condition:
        raise TrialError(text)


def relative(rel):
    value = PurePosixPath(rel)
    need(not value.is_absolute() and value.as_posix() == rel and "\\" not in rel and ":" not in rel
         and all(p not in ("..", ".") and p == p.rstrip(". ") for p in value.parts), "Unsafe relative path")
    return value


def kind(path, directory=False, optional=False):
    try:
        info = path.lstat()
    except FileNotFoundError:
        if optional:
            return None
        raise
    need(not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
         and (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode), f"Unexpected file or reparse point: {path}")
    return info


def directory_chain(path):
    need(path.is_absolute(), "Absolute ordinary root required")
    for parent in (*reversed(path.parents), path):
        kind(parent, directory=True)


def stable(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def exact_pin(path):
    before = kind(path, optional=True)
    if before is None:
        return None
    need(before.st_size <= MAX_FILE, f"File exceeds trial bound: {path.name}")
    with path.open("rb") as stream:
        need(stable(os.fstat(stream.fileno())) == stable(before), "File replaced")
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        need(stable(os.fstat(stream.fileno())) == stable(before), "File changed during read")
    need(stable(kind(path)) == stable(before), "File changed after read")
    return Pin(before.st_size, digest)


def read_exact(path, expected):
    need(expected.bytes <= 16 << 10 and exact_pin(path) == expected, f"Pinned small file changed: {path.name}")
    with path.open("rb") as stream:
        data = stream.read(expected.bytes + 1)
    need(Pin(len(data), hashlib.sha256(data).hexdigest()) == expected, f"Pinned bytes changed: {path.name}")
    return data


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def marker_matches(path, marker):
    info = kind(path, optional=True)
    if info is None or info.st_size != len(marker):
        return False
    with path.open("rb") as stream:
        return (stable(os.fstat(stream.fileno())) == stable(info)
                and stream.read(len(marker) + 1) == marker
                and stable(kind(path)) == stable(info))


def write_new(path, payload):
    with path.open("xb") as stream:
        touched = stream.write(payload)
        need(touched == len(payload), "Incomplete staging record")
        stream.flush()
        os.fsync(stream.fileno())


@dataclass(frozen=True)
class Pin:
    bytes: int
    sha256: str

    @staticmethod
    def parse(value):
        n, sha = value["bytes"], value["sha256"]
        need(type(n) is int and 0 < n <= MAX_FILE and re.fullmatch("[0-9a-f]{64}", sha), "Invalid file pin")
        return Pin(n, sha)


@dataclass(frozen=True)
class Change:
    rel: str
    original: Pin
    candidate: Pin | None


class TrialPlan:
    def __init__(self, payload):
        data = json.loads(payload)
        self.schema = data["schema"]
        need(self.schema in (BYTE_EQUIVALENCE, EXTRAS_ONLY), "Unexpected TrialPlan schema")
        self.extras_only = self.schema == EXTRAS_ONLY
        need(data["matchedEngineFiles"] == 537 and data["matchedUnityAssets"] == 5, "Unexpected selection evidence")
        need(re.fullmatch("[0-9a-f]{64}", data["profileSha256"]), "Expected D profile hash")
        self.profile_sha256 = data["profileSha256"]
        self.sha256 = hashlib.sha256(payload).hexdigest()
        if self.extras_only:
            need((data["role"], data["game"], data["scenario"], data["opponents"], data["maxUnits"], data["extremeTroops"])
                 == ("D-FIRST500-ADDONS-PARKED", r"D:\SHCDE-rig\game", "S5", 2, 500, True),
                 "Unexpected extras-only role")
            need(data["extremeTroops"] is True and "changes" not in data and
                 all(set(row) == {"path", "dOriginal"} for row in data["park"] + data["observeOnly"]),
                 "Extras-only must have no replacement group")
            guards = tuple((row["path"], Pin.parse(row["dOriginal"])) for row in data["observeOnly"])
            need(len(guards) == 3 and {rel for rel, _ in guards} == CONFIGS and
                 all(pin.bytes <= 16 << 10 for _, pin in guards), "Unexpected observe-only config pins")
            self.observe_only = guards
            self.changes = tuple(Change(row["path"], Pin.parse(row["dOriginal"]), None) for row in data["park"])
            expected = 37
        else:
            self.observe_only = ()
            self.changes = tuple(Change(row["path"], Pin.parse(row["original"]),
                                        Pin.parse(row["candidate"]) if row["candidate"] is not None else None)
                                 for row in data["changes"])
            expected = 40
        need(len(self.changes) == expected and len({c.rel.casefold() for c in self.changes}) == expected,
             "Unexpected selection size")
        configs = set()
        counts = {key: 0 for key in ADDONS}
        for change in self.changes:
            parts = relative(change.rel).parts
            if change.candidate is not None:
                need(change.rel in CONFIGS and change.candidate != change.original and
                     max(change.original.bytes, change.candidate.bytes) <= 16 << 10, "Unexpected config change")
                configs.add(change.rel)
            else:
                need(len(parts) >= 4 and parts[:2] == ("BepInEx", "plugins") and parts[2] in ADDONS and
                     is_loader_file(parts[-1]), "Unexpected parked file class")
                counts[parts[2]] += 1
        expected_configs = set() if self.extras_only else CONFIGS
        need(configs == expected_configs and counts == ADDONS and sum(c.original.bytes for c in self.changes) <= 16 << 20,
             "Unexpected trial file cohort")


def is_loader_file(name):
    return name.casefold().endswith((".dll", ".cfg")) or name.casefold() == "info.json"


class InstallLease:
    """Checks the maintained runner's exact D install lease at each change."""
    def __init__(self, game, session, token):
        self.path = game / "BepInEx/byzantine-install.lock"
        self.session = session
        self.token = token

    def require(self):
        need(re.fullmatch("[0-9a-f]{16}", self.token), "Exact non-nested install lease required")
        item = kind(self.path)
        need(item.st_size <= 8192, "Unexpected install-lock extent")
        locked = json.loads(self.path.read_bytes())
        need(stable(kind(self.path)) == stable(item), "Install lease changed while checked")
        need(locked.get("token") == self.token and locked.get("session") == self.session and
             datetime.fromisoformat(locked["expires"]) > datetime.now().astimezone(), "Trial install lease changed or expired")


class TrialFiles:
    def __init__(self, plan, source, rig, run_id, lease, require_quiet, move=os.rename):
        need(RUN_ID.fullmatch(run_id), "Unsafe trial run ID")
        need((source is None) == plan.extras_only, "Only byte-equivalence may have a C source")
        self.plan = plan
        self.source, self.rig = source, rig
        self.game = rig / "game"
        prefix = "s5-d-extras-" if plan.extras_only else "s5-c-profile-"
        self.stage = rig / "aside" / (prefix + run_id)
        self.hold = rig / "state/HOLD"
        self.intent = self.stage / "INTENT.json"
        self.completed = self.stage / "RESTORED.json"
        self.lease, self.require_quiet, self.move = lease, require_quiet, move
        self.marker = compact({"schema": "s5-c-profile-overlay/1", "run": run_id, "plan": plan.sha256})
        for path in (self.game, self.stage.parent, self.hold.parent):
            directory_chain(path)
        if source is not None:
            directory_chain(source)
        need(source != self.game and self.game.drive.casefold() == self.stage.drive.casefold(), "Stage must be on the D game volume")
        need(lease.path == self.game / "BepInEx/byzantine-install.lock", "Trial has the wrong install lease")

    def require_owner(self):
        self.require_quiet()
        self.lease.require()

    def require_profile(self):
        path = self.rig / "state/active-profile.json"
        pin = exact_pin(path)
        need(pin is not None and pin.sha256 == self.plan.profile_sha256, "D active profile changed")
        for rel, expected in self.plan.observe_only:
            config = self.game / relative(rel)
            directory_chain(config.parent)
            need(exact_pin(config) == expected, f"Observe-only D config changed: {rel}")

    def require_owned_hold(self, optional=False):
        found = kind(self.hold, optional=True)
        if found is None and optional:
            return False
        need(marker_matches(self.hold, self.marker), "D HOLD belongs to another operation")
        return True

    def paths(self, change, prepared):
        rel = relative(change.rel)
        active = self.game / rel
        original = self.stage / "original" / rel
        candidate = self.stage / "candidate" / rel
        directory_chain(active.parent)
        if prepared:
            directory_chain(original.parent)
            directory_chain(candidate.parent)
        return active, original, candidate

    def addon_membership(self):
        actual = set()
        visited = 0
        for folder in ADDONS:
            root = self.game / "BepInEx/plugins" / folder
            directory_chain(root)
            todo = [root]
            while todo:
                path = todo.pop()
                with os.scandir(path) as scan:
                    for item in scan:
                        visited += 1
                        need(visited <= 1200, "D add-on census exceeds its bound")
                        info = item.stat(follow_symlinks=False)
                        need(not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                             "D add-on selection contains a reparse point")
                        relpath = path / item.name
                        if stat.S_ISDIR(info.st_mode) and item.name.casefold() != "diagnostics":
                            todo.append(relpath)
                        elif stat.S_ISREG(info.st_mode) and is_loader_file(item.name):
                            actual.add(relpath.relative_to(self.game).as_posix())
        return actual

    def expected_addons(self):
        return {change.rel for change in self.plan.changes if change.candidate is None}

    def require_original(self, prepared=False):
        need(self.addon_membership() == self.expected_addons(), "Original D loader membership changed")
        for change in self.plan.changes:
            active, original, _ = self.paths(change, prepared=prepared)
            need(exact_pin(active) == change.original and (not prepared or exact_pin(original) is None),
                 f"Original D preimage was not restored: {change.rel}")

    def transfer(self, source, destination, pin):
        self.require_owner()
        self.require_owned_hold()
        need(exact_pin(source) == pin and exact_pin(destination) is None, "Refusing a changed move preimage")
        self.require_owner()
        # Windows same-volume rename refuses an existing destination. No original is deleted.
        self.move(source, destination)
        need(exact_pin(destination) == pin and exact_pin(source) is None, "Move readback mismatch")

    def apply(self):
        self.require_owner()
        self.require_profile()
        need(kind(self.hold, optional=True) is None and kind(self.stage, directory=True, optional=True) is None,
             "Existing HOLD or trial park")
        need(self.addon_membership() == self.expected_addons(), "D add-on membership differs from the sealed profile")
        payloads = {}
        for change in self.plan.changes:
            active, _, _ = self.paths(change, prepared=False)
            need(exact_pin(active) == change.original, f"D original changed: {change.rel}")
            if change.candidate is not None:
                src = self.source / relative(change.rel)
                directory_chain(src.parent)
                payloads[change.rel] = read_exact(src, change.candidate)
        self.stage.mkdir()
        for change in self.plan.changes:
            _, original, candidate = self.paths(change, prepared=False)
            original.parent.mkdir(parents=True, exist_ok=True)
            candidate.parent.mkdir(parents=True, exist_ok=True)
            if change.candidate is not None:
                write_new(candidate, payloads[change.rel])
        write_new(self.intent, self.marker)
        self.require_owner()
        write_new(self.hold, self.marker)
        for change in self.plan.changes:
            active, original, candidate = self.paths(change, prepared=True)
            self.transfer(active, original, change.original)
            if change.candidate is not None:
                self.transfer(candidate, active, change.candidate)
        need(self.addon_membership() == set(), "A D-only loader file remains visible")
        self.require_profile()
        write_new(self.stage / "APPLIED.json", self.marker)

    def restore(self):
        self.require_owner()
        self.require_profile()
        directory_chain(self.stage)
        need(marker_matches(self.intent, self.marker), "Trial intent does not match this run and plan")
        applied = self.stage / "APPLIED.json"
        if kind(applied, optional=True) is not None:
            need(marker_matches(applied, self.marker), "Existing apply marker belongs to a different trial")
        already_restored = kind(self.completed, optional=True) is not None
        if already_restored:
            need(marker_matches(self.completed, self.marker), "Existing restore marker belongs to a different trial")
        has_hold = self.require_owned_hold(optional=True)
        pending = []
        present_addons = set()
        # Read every file before mutating any of them. Unknown bytes leave the entire
        # state intact for the owner, rather than partially restoring over a foreign write.
        for change in self.plan.changes:
            active, original, candidate = self.paths(change, prepared=True)
            live, parked, staged = (exact_pin(p) for p in (active, original, candidate))
            need(staged is None or staged == change.candidate, f"Candidate unexpectedly changed: {change.rel}")
            if parked is None:
                need(live == change.original, f"Unknown active file after staging: {change.rel}")
                if change.candidate is None:
                    present_addons.add(change.rel)
                continue
            need(has_hold and parked == change.original and (live is None or live == change.candidate) and
                 (live is None or staged is None), f"Foreign or conflicting restore state: {change.rel}")
            pending.append((change, active, original, candidate, live))
        need(self.addon_membership() == present_addons, "Unexpected D add-on appeared while the trial was armed")
        need(not (already_restored and pending), "A recorded restore unexpectedly has parked originals")
        for change, active, original, candidate, live in reversed(pending):
            if live is not None:
                self.transfer(active, candidate, live)
            self.transfer(original, active, change.original)
        self.require_original(prepared=True)
        self.require_profile()
        if not already_restored:
            write_new(self.completed, self.marker)
        if has_hold:
            self.require_owner()
            self.require_owned_hold()
            self.hold.unlink()

    def recover(self):
        """Recover one persisted attempt using its exact run ID, plan and current owner lease."""
        self.require_owner()
        self.require_profile()
        stage = kind(self.stage, directory=True, optional=True)
        if stage is None or kind(self.intent, optional=True) is None:
            need(kind(self.hold, optional=True) is None, "HOLD exists without this trial's intent")
            self.require_original()
            return "never-armed"
        self.restore()
        return "restored"
