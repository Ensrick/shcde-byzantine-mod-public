"""Bounded retirement of explicitly owned, unused derived Mesh IDs.

This module never unlinks users or discovers IDs to delete. The caller supplies
its allocation-time identity ledger and its capture's protected source roots.
Deadlines/checkpoints bound Python work between calls; they cannot interrupt a
native remove/census call. An outer owned-process watchdog remains necessary.
"""
from dataclasses import dataclass
from itertools import islice
import math
import time

from mesh_ownership_probe import ownership

MAX_MESHES = 512
CHUNK_SIZE = 16
MAX_SECONDS = 30.
MAX_MAIN_MESHES = 50000


def need(value, message):
    if not value:
        raise RuntimeError(message)


@dataclass(frozen=True)
class MeshIdentity:
    pointer: int
    session_uid: int
    name: str

    @classmethod
    def capture(cls, mesh):
        value = cls(int(mesh.as_pointer()), int(mesh.session_uid), mesh.name)
        need(value.pointer > 0 and value.session_uid > 0 and type(value.name) is str and value.name,
            "Invalid allocation-time Mesh identity")
        return value


class MeshCleanupError(RuntimeError):
    def __init__(self, message, receipt):
        super().__init__(message)
        self.receipt = receipt


def local_guard(mesh, identity, bpy, capture, owned, unregistered):
    """No inventory traversal; exact allocation and current native ID proofs."""
    p = identity.pointer
    need(owned.get(p) is mesh and int(mesh.as_pointer()) == p
        and int(mesh.session_uid) == identity.session_uid and mesh.name == identity.name
        and bpy.data.meshes.get(identity.name) is mesh and mesh.library is None
        and mesh.users == 0 and not mesh.use_fake_user and not mesh.use_extra_user,
        "Owned Mesh identity/library/users changed; refuse cleanup")
    registered = capture._owned["meshes"]
    need(registered.get(p) is mesh or (p not in registered
        and unregistered.get(p) == (mesh, identity.session_uid)),
        "Mesh lacks exact registered/provisional allocation ownership")


def preflight(meshes, bpy, capture, owned, unregistered, identities):
    """One fresh combined ownership census, including provisional allocations."""
    protected = capture._protected_geometry() | capture._protected["meshes"]
    parking = capture._parking
    if parking is not None:
        protected = protected | {int(parking.as_pointer())}
    for p, mesh in meshes:
        need(p in identities and identities[p].pointer == p and p not in protected,
            "Refuse removal of unowned/protected derived geometry")
        local_guard(mesh, identities[p], bpy, capture, owned, unregistered)
    rows = ownership([mesh for _, mesh in meshes], bpy.data.objects, {}, protected_meshes=protected)
    need(all(row["users"] == 0 and row["object_owner_count"] == 0
        and row["users_minus_object_owners"] == 0 and not row["use_fake_user"]
        and not row["protected_mesh"] for row in rows),
        "Owned Mesh has external users; refuse cleanup")


def retire_owned(bpy, capture, owned, unregistered, identities, *, selected=None,
        after_retire=None, checkpoint=None, deadline=None, clock=time.monotonic):
    """Retire selected owned IDs with a pre-delete census and per-chunk renewal.

    Every ACK immediately updates ownership maps. A failure carries a primitive
    partial receipt; unresolved IDs remain registered and keep the source lease.
    Checkpoints run only before a census or after a chunk, never between the
    final scalar proof and its native remove. Returning False requests abort.
    """
    began = clock()
    deadline = began+MAX_SECONDS if deadline is None else deadline
    need(type(deadline) in (int, float) and math.isfinite(deadline) and deadline <= began+MAX_SECONDS,
        "Finite cleanup deadline at most30 seconds required")
    need(len(owned) <= MAX_MESHES, "Explicit bounded owned Mesh map required")
    selected = tuple(owned) if selected is None else tuple(islice(selected, MAX_MESHES+1))
    need(len(selected) <= MAX_MESHES and len(set(selected)) == len(selected)
        and all(p in owned and p in identities for p in selected),
        "Explicit bounded owned Mesh selection required")
    receipt = dict(complete=False, requested_meshes=len(selected), removed_meshes=0,
        remaining_owned_ids=len(owned), removed_ids=[], uncertain_ids=[], ownership_censuses=0,
        completed_chunks=0, chunk_size=CHUNK_SIZE, seconds=0., stage="before_preflight")

    def snapshot(stage):
        receipt.update(stage=stage, remaining_owned_ids=len(owned), seconds=max(0., clock()-began))
        return {key: list(value) if type(value) is list else value for key, value in receipt.items()}

    def check(stage, *, publish=False):
        need(clock() < deadline, "Owned Mesh cleanup deadline reached")
        if publish and checkpoint is not None:
            need(checkpoint(snapshot(stage)) is not False, "Owned Mesh cleanup cancelled")
            need(clock() < deadline, "Owned Mesh cleanup deadline reached")

    def ack(p, mesh):
        # Native wrappers may already be invalid: use only saved primitives and
        # Python object identity after the deletion has been confirmed.
        owned.pop(p)
        if capture._owned["meshes"].get(p) is mesh:
            capture._owned["meshes"].pop(p)
        unregistered.pop(p, None)
        identities.pop(p)
        receipt["removed_ids"].append(p)
        receipt["removed_meshes"] += 1
        if after_retire is not None:
            after_retire(p, mesh)

    def absent_after_error(identity):
        # Only an exceptional native failure needs a whole-Main absence check.
        # A rename during a failing callback is not proof of deletion.
        for ordinal, value in enumerate(bpy.data.meshes):
            need(ordinal < MAX_MAIN_MESHES, "Finite exceptional Mesh census exceeded")
            if ordinal % 128 == 0:
                check("reconciling_remove_error")
            if int(value.as_pointer()) == identity.pointer:
                return False
        return True

    try:
        check("before_preflight", publish=True)
        if selected:
            preflight(tuple((p, owned[p]) for p in selected), bpy, capture, owned, unregistered, identities)
            receipt["ownership_censuses"] += 1
        for offset in range(0, len(selected), CHUNK_SIZE):
            check("before_chunk", publish=True)
            chunk = tuple((p, owned[p]) for p in selected[offset:offset+CHUNK_SIZE])
            preflight(chunk, bpy, capture, owned, unregistered, identities)
            receipt["ownership_censuses"] += 1
            for p, mesh in chunk:
                check("before_remove")
                identity = identities[p]
                local_guard(mesh, identity, bpy, capture, owned, unregistered)
                try:
                    bpy.data.meshes.remove(mesh, do_unlink=False)
                except BaseException:
                    try:
                        if absent_after_error(identity):
                            ack(p, mesh)
                    except BaseException:
                        receipt["uncertain_ids"].append(p)
                    raise
                if bpy.data.meshes.get(identity.name) is not None:
                    receipt["uncertain_ids"].append(p)
                    raise RuntimeError("Owned Mesh deletion did not acknowledge name absence")
                ack(p, mesh)
            receipt["completed_chunks"] += 1
            check("after_chunk", publish=True)
        receipt["complete"] = True
        return snapshot("complete")
    except BaseException as error:
        receipt["error"] = repr(error)
        partial = snapshot("interrupted")
        if isinstance(error, (KeyboardInterrupt, SystemExit)):
            error.cleanup_receipt = partial
            raise
        raise MeshCleanupError("Owned Mesh cleanup interrupted: "+str(error), partial) from error
