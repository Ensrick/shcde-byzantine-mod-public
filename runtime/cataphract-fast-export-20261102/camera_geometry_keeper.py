"""Default-off camera-only keepers for explicitly owned derived geometry.

No renderer or source-ID manipulation. A keeper is behind the orthographic camera
and invisible to every secondary ray. Native Cycles retention and pixel equality
remain a separate fixture gate; nonzero RNA visibility alone is not that proof.
"""
import math
from collections import Counter

MAX_MESHES = 256
VISIBILITY = ("visible_camera", "visible_diffuse", "visible_glossy",
              "visible_transmission", "visible_volume_scatter", "visible_shadow")


def need(value, message):
    if not value:
        raise RuntimeError(message)


def parking_translation(bounds, camera_matrix, clip_start, margin=1.):
    """Place the entire local AABB strictly behind an unscaled camera plane."""
    need(len(bounds) == 2 and all(len(v) == 3 for v in bounds), "Finite local AABB required")
    need(len(camera_matrix) == 4 and all(len(r) == 4 for r in camera_matrix), "Affine camera matrix required")
    vals = [v for row in bounds for v in row] + [v for row in camera_matrix for v in row]
    need(all(type(v) in (int, float) and math.isfinite(v) for v in vals), "Finite numeric bounds/matrix required")
    need(all(bounds[0][i] <= bounds[1][i] for i in range(3)), "Ordered local bounds required")
    need(type(clip_start) in (int, float) and math.isfinite(clip_start) and clip_start > 0
         and type(margin) in (int, float) and math.isfinite(margin) and margin >= 1., "Positive clip and at least1m margin required")
    need(tuple(camera_matrix[3]) == (0., 0., 0., 1.), "Affine camera bottom row required")
    axes = [[camera_matrix[r][c] for r in range(3)] for c in range(3)]
    need(all(abs(sum(a*b for a, b in zip(axes[i], axes[j])) - int(i == j)) < 1e-5
             for i in range(3) for j in range(3)), "Unscaled orthonormal camera required")
    direction = [-v for v in axes[2]]
    center = [(a+b)/2 for a, b in zip(*bounds)]
    radius = sum(abs(direction[i])*(bounds[1][i]-bounds[0][i])/2 for i in range(3))
    location = [camera_matrix[i][3] - direction[i]*(radius+clip_start+margin)-center[i]
                for i in range(3)]
    # Evaluate all8 corners rather than relying on the derivation alone.
    maximum = max(sum((bounds[(bits >> i) & 1][i]+location[i]-camera_matrix[i][3])*direction[i]
                      for i in range(3)) for bits in range(8))
    need(math.isfinite(maximum) and maximum <= -clip_start-margin+1e-6,
         "Owned geometry did not fit behind camera plane")
    return tuple(location), maximum


class CameraGeometryKeepers:
    """Caller supplies an owned Scene, camera and immutable derived Mesh IDs.

    The on_create callback immediately registers each new Object with the caller's
    complete Main/ownership guard. close() removes only these objects, after an
    all-or-nothing ownership preflight; the caller must retire those registrations.
    """
    def __init__(self, bpy, scene, camera, meshes, *, protected_meshes, on_create, keepers_per_mesh=1):
        self.bpy, self.scene, self.camera = bpy, scene, camera
        self.meshes = tuple(meshes)
        self.objects, self.records, self.closed = [], [], False
        need(type(keepers_per_mesh) is int and keepers_per_mesh in (1, 2),
             "One or two explicit keepers per derived mesh required")
        self.keepers_per_mesh = keepers_per_mesh
        need(callable(on_create), "Immediate caller ownership registration required")
        self.on_create = on_create
        ids = [m.as_pointer() for m in self.meshes]
        need(0 < len(ids) <= MAX_MESHES and len(set(ids)) == len(ids), "Unique bounded derived meshes required")
        self.bindings = tuple(m for m in self.meshes for _ in range(keepers_per_mesh))
        need(not set(ids) & set(protected_meshes), "Protected source geometry cannot acquire a keeper")
        need(camera.type == "CAMERA" and camera.data.type == "ORTHO"
             and camera.as_pointer() in {x.as_pointer() for x in scene.objects}, "Owned scene orthographic camera required")
        need(all(m.as_pointer() in {x.as_pointer() for x in bpy.data.meshes}
                 and m.library is None and not m.use_fake_user and not m.use_extra_user
                 and 0 < len(m.vertices) <= 1_000_000 for m in self.meshes),
             "Live local nonfake derived meshes with bounded vertices required")
        self.initial_users = {m.as_pointer(): m.users for m in self.meshes}

    def build(self):
        need(not self.closed and not self.objects, "Keepers build only once")
        from mathutils import Matrix
        camera = tuple(tuple(float(v) for v in r) for r in self.camera.matrix_world)
        boxes = {}
        for index, mesh in enumerate(self.bindings):
            if mesh.as_pointer() not in boxes:
                low = [min(float(v.co[i]) for v in mesh.vertices) for i in range(3)]
                high = [max(float(v.co[i]) for v in mesh.vertices) for i in range(3)]
                location, depth = parking_translation((low, high), camera, float(self.camera.data.clip_start))
                boxes[mesh.as_pointer()] = (low, high, location, depth)
            low, high, location, depth = boxes[mesh.as_pointer()]
            ob = self.bpy.data.objects.new("CAT_Geometry_Keeper_"+str(index), mesh)
            self.objects.append(ob)  # Own before callback/link/property setters.
            self.on_create(ob)
            self.scene.collection.objects.link(ob)
            ob.matrix_world = Matrix.Translation(location)
            for name in VISIBILITY:
                setattr(ob, name, name == "visible_camera")
            ob.hide_render = False
            self.records.append(dict(object=ob.as_pointer(), mesh=mesh.as_pointer(),
                location=list(location), maximum_camera_depth=depth, bounds=[low, high]))
        return self.validate()

    def validate(self):
        need(not self.closed and len(self.objects) == len(self.bindings) == len(self.records)
             and len(self.objects) <= MAX_MESHES*2, "Complete bounded live keepers required")
        live = {x.as_pointer() for x in self.bpy.data.objects}
        for ob, mesh, record in zip(self.objects, self.bindings, self.records):
            need(ob.as_pointer() in live and ob.data == mesh and ob.library is None
                 and not ob.use_fake_user and not ob.use_extra_user and ob.parent is None
                 and len(ob.modifiers) == len(ob.constraints) == 0
                 and tuple(ob.users_collection) == (self.scene.collection,) and ob.users == 1,
                 "Keeper acquired foreign identity, ownership or modifiers")
            need(mesh.users == self.initial_users[mesh.as_pointer()]+self.keepers_per_mesh,
                 "Derived mesh acquired or lost an owner while retained")
            need(not ob.hide_render and all(getattr(ob, k) == (k == "visible_camera") for k in VISIBILITY)
                 and all(slot.link == "DATA" for slot in ob.material_slots), "Keeper ray/material isolation changed")
            # Camera changes require rebuilding/explicitly retuning, never silently accepting stale parking.
            matrix = tuple(tuple(float(v) for v in r) for r in self.camera.matrix_world)
            location, depth = parking_translation(record["bounds"], matrix, float(self.camera.data.clip_start))
            need(all(abs(float(ob.matrix_world[r][c])-(location[r] if c == 3 and r < 3 else float(r == c))) <= 1e-5
                     for r in range(4) for c in range(4))
                 and depth < 0, "Keeper is no longer behind the current camera")
        return dict(complete=True, objects=len(self.objects), meshes=len(self.meshes),
                    keepers_per_mesh=self.keepers_per_mesh, camera_only=True,
                    raw_records=self.records, native_geometry_retention_proven=False)

    def close(self):
        if self.closed:
            return dict(complete=True, already_closed=True, removed=0)
        if len(self.objects) == len(self.bindings) == len(self.records):
            self.validate()
        else:
            # Partial construction can retire only objects with exactly these known links.
            live = {o.as_pointer() for o in self.bpy.data.objects}
            created = Counter(m.as_pointer() for m in self.bindings[:len(self.objects)])
            need(len(self.objects) <= len(self.bindings)
                 and all(ob.as_pointer() in live and ob.data == self.bindings[index]
                         and ob.library is None and not ob.use_fake_user and not ob.use_extra_user
                         and ob.users == len(ob.users_collection)
                         and all(c == self.scene.collection for c in ob.users_collection)
                         for index, ob in enumerate(self.objects))
                 and all(mesh.users == self.initial_users[mesh.as_pointer()]+created[mesh.as_pointer()]
                         for mesh in self.meshes),
                 "Partial keeper acquired foreign identity or owners")
        for ob in self.objects:
            self.bpy.data.objects.remove(ob, do_unlink=True)
        need(all(m.users == self.initial_users[m.as_pointer()] for m in self.meshes),
             "Keeper close changed original derived-mesh users")
        count = len(self.objects)
        self.objects.clear()
        self.closed = True
        return dict(complete=True, already_closed=False, removed=count, mesh_users_restored=True)
