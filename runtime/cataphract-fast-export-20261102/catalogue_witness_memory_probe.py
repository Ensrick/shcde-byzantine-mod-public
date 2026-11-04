"""Profiling-only Python witness graphs; never imports bpy or loads a Scene.

Reports selected-root reachable sys.getsizeof bytes, not process RAM, allocator
overhead, native ownership or guaranteed reclaim. Root bounds the Python child.
"""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sys
import time
from types import MappingProxyType, SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[1]
MAX_NODES = 2_000_000
MAX_BYTES = 512*2**20


def need(value, message):
    if not value: raise RuntimeError(message)


@dataclass
class Measurement:
    ids: set
    shallow_bytes: int
    by_type: dict
    array_view_nbytes: int

    def summary(self):
        return dict(unique_objects=len(self.ids), shallow_bytes=self.shallow_bytes,
            by_type=self.by_type, logical_array_view_bytes_including_base_views=self.array_view_nbytes)


class GraphSizer:
    """Whitelist traversal; shared identities count once across selected roots."""
    def __init__(self, np=None, *, max_nodes=MAX_NODES, max_bytes=MAX_BYTES):
        need(type(max_nodes) is int and 0 < max_nodes <= MAX_NODES
            and type(max_bytes) is int and 0 < max_bytes <= MAX_BYTES, "Bounded graph census required")
        self.np, self.max_nodes, self.max_bytes = np, max_nodes, max_bytes

    def measure(self, roots, *, exclude=()):
        need(type(roots) in (list, tuple) and len(roots) <= 64
            and type(exclude) in (set, frozenset, list, tuple) and len(exclude) <= self.max_nodes,
            "Finite selected-root and excluded-identity containers required")
        seen, excluded, pending = set(), set(exclude), list(roots)
        total = view_bytes = 0
        by_type = {}
        def push(values):
            need(len(pending)+len(values) <= 2*self.max_nodes,
                "Selected witness traversal frontier bound exceeded")
            pending.extend(values)
        while pending:
            value = pending.pop(); pointer = id(value)
            if pointer in seen or pointer in excluded: continue
            kind = type(value)
            known = kind in (dict, list, tuple, str, bytes, int, float, bool, type(None), MappingProxyType)
            array = self.np is not None and kind is self.np.ndarray
            need(known or array, "Unknown selected witness object: "+kind.__name__)
            need(len(seen) < self.max_nodes, "Selected witness object bound exceeded")
            size = sys.getsizeof(value)
            need(total+size <= self.max_bytes, "Selected witness shallow-byte bound exceeded")
            seen.add(pointer); total += size
            name = kind.__name__
            row = by_type.setdefault(name, dict(objects=0, shallow_bytes=0))
            row["objects"] += 1; row["shallow_bytes"] += size
            if kind is dict:
                push(value.keys()); push(value.values())
            elif kind in (list, tuple): push(value)
            elif kind is MappingProxyType:
                # Public proxy access exposes keys/values, not backing-table
                # storage/identity. That small table is explicitly excluded.
                push(value.keys()); push(value.values())
            elif array:
                need(value.dtype.str in ("<f8", "<i4") and not value.dtype.hasobject
                    and value.flags.c_contiguous and not value.flags.writeable,
                    "Only exact readonly retained numeric fields are profiled")
                view_bytes += value.nbytes
                if value.base is not None:
                    need(type(value.base) in (bytes, self.np.ndarray), "Unknown numeric backing owner")
                    pending.append(value.base)
                else:
                    need(value.flags.owndata, "Unowned numeric data has no declared backing")
                # sys.getsizeof includes owning ndarray data. A view excludes
                # its data; the base ndarray/immutable bytes is counted once.
        return Measurement(seen, total, by_type, view_bytes)


def bundle_roots(bundle):
    return [bundle.manifest, bundle.bindings, bundle.frame, bundle.result,
        bundle.points, bundle.triangles, bundle.input_pins, bundle._record_seals]


def loader_roots(loader):
    return [loader._catalogue, loader.expected, loader.native,
        loader.active_case, loader.materials, loader.image_metadata_restoration]


def alias_model(bundle, loader, *, gpu):
    """Counterfactual reachability only; no production mutation or promotion."""
    source = bundle.manifest
    fields = source["fields"]
    if gpu:
        render = dict(fields["policy"]["render"], threads=2)
        fields = dict(fields, policy=dict(fields["policy"], render=render))
    projection = dict(loader.expected, native=source["native"], scene_name=source["scene_name"],
        file=source["file"], fields=fields, case_fields={"__canonical_catalogue__": fields},
        material_names=source["material_names"])
    need(projection == loader.expected, "Alias model must preserve every projected field value")
    return [source, projection, loader.native,
        loader.active_case, loader.materials, loader.image_metadata_restoration]


def build_data_loader(bundle, np, *, gpu):
    """Run actual constructors with two explicitly omitted native boundaries.

    Native _Owner construction and GPU role launch observation are not profiled
    or qualified. Actual manifest validation/projection/size/file hash code runs.
    No load(), Scene, bpy module, counters or native-owner methods are invoked.
    """
    import frozen_catalogue as catalogue
    import frozen_pose as native
    from catalogue_thread_role import Cpu1ToGpu2Role
    class ExcludedNativeOwner:
        def __init__(self, bpy): self.profiling_boundary_omitted = True
    metadata = SimpleNamespace(app=SimpleNamespace(background=True,
        version=(4, 4, 0), build_hash=b"05377985c527"))
    role = object.__new__(Cpu1ToGpu2Role) if gpu else None
    original_owner, original_runtime = native._Owner, Cpu1ToGpu2Role.check_runtime
    with patch.object(native, "_Owner", ExcludedNativeOwner), \
         patch.object(Cpu1ToGpu2Role, "check_runtime", return_value={}):
        loader = catalogue.CatalogueLoader(metadata, np,
            bundle.directory/"FROZEN_FULL_CATALOGUE.blend", bundle.manifest, thread_role=role)
    need(native._Owner is original_owner and Cpu1ToGpu2Role.check_runtime is original_runtime,
        "Profiling-only omitted boundaries were not restored")
    need("bpy" not in sys.modules, "Python witness profile must not import Blender")
    return loader


def profile_loader(bundle, np, sizer, baseline, *, gpu):
    loader = build_data_loader(bundle, np, gpu=gpu)
    roots = bundle_roots(bundle)
    combined = sizer.measure(roots+loader_roots(loader))
    extra = sizer.measure(loader_roots(loader), exclude=baseline.ids)
    aliases = dict(bundle_catalogue_same=loader._catalogue is bundle.manifest,
        fields_and_case_fields_same=loader.expected["fields"] is loader.expected["case_fields"]["__canonical_catalogue__"],
        projected_fields_same_as_loader=loader.expected["fields"] is loader._catalogue["fields"])
    components = {key: sizer.measure([value]).summary()
        for key, value in loader._catalogue["fields"].items()}
    model = alias_model(bundle, loader, gpu=gpu)
    modeled = sizer.measure(roots+model)
    need(modeled.shallow_bytes <= combined.shallow_bytes, "Counterfactual unexpectedly increases selected graph")
    return dict(role="CPU1_TO_GPU2_DATA_ONLY" if gpu else "CPU1_DATA_ONLY",
        actual_selected_union=combined.summary(), additional_to_bundle=extra.summary(), aliases=aliases,
        catalogue_field_components=components, counterfactual_shared_union=modeled.summary(),
        counterfactual_selected_bytes_reduction=combined.shallow_bytes-modeled.shallow_bytes,
        counterfactual_requires_separate_immutable_seal_lifecycle_qualification=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args()
    from hybrid_batch_probe import pin_sources
    paths = [HERE/name for name in ("catalogue_witness_memory_probe.py", "catalogue_snapshot.py",
        "frozen_catalogue.py", "frozen_pose.py", "catalogue_thread_role.py", "frozen_shader_fields.py")]
    pins = pin_sources(args.source_ref, paths=paths)
    work = ROOT/"_work/cataphract-fast-export-20261102"
    output, directory = args.out.resolve(), args.input.resolve()
    need(output.is_relative_to(work.resolve()) and directory.is_relative_to(work.resolve())
        and not output.exists() and not output.is_relative_to(directory), "Fresh owned profile and protected input required")
    need(0 < (directory/"CATALOGUE_INPUT.json").stat().st_size <= 16*2**20,
        "Profiling input catalogue exceeds16MiB")
    began = time.monotonic()
    import numpy as np
    from catalogue_snapshot import CatalogueBundle
    need("bpy" not in sys.modules, "No Blender import in Python witness profile")
    bundle = CatalogueBundle.read(directory, np)
    sizer = GraphSizer(np)
    baseline = sizer.measure(bundle_roots(bundle))
    result = dict(schema="cat-python-witness-ownership-profile/1", complete=False,
        native_Blender_launched=False, source_ref=args.source_ref,
        scope="Selected-root reachable sys.getsizeof bytes, not whole-process ownership, OS RAM or allocator overhead",
        excluded=["Native ABI observation and _Owner allocation", "GPU role launch validation",
            "Native/C heaps and RNA objects", "Path/class/module/NumPy dtype registries",
            "GPU role factory proof and native memory-sampler state",
            "MappingProxyType backing-table storage/identity (public API exposes only proxy and children)",
            "Post-native Snapshot matrices/carriers and material/pool bookkeeping", "Profiler traversal storage"],
        bundle=baseline.summary(), input_pins=bundle.input_pins,
        cpu=profile_loader(bundle, np, sizer, baseline, gpu=False),
        gpu_role=profile_loader(bundle, np, sizer, baseline, gpu=True),
        actual_RAM_reduction_verified=False, GPU_fit_qualified=False)
    bundle.verify_files()
    loaded = [Path(module.__file__).resolve() for module in tuple(sys.modules.values())
        if isinstance(getattr(module, "__file__", None), str)
        and Path(module.__file__).resolve().is_relative_to(ROOT)
        and Path(module.__file__).suffix == ".py"]
    pins.update(pin_sources(args.source_ref, paths=loaded))
    need(pin_sources(args.source_ref, paths=[ROOT/name for name in pins]) == pins,
        "Executed Python profile source changed")
    need("bpy" not in sys.modules, "Unexpected native Blender import")
    result.update(complete=True, source_files=pins, seconds=time.monotonic()-began,
        Python=dict(version=sys.version, implementation=sys.implementation.name), numpy=np.__version__)
    raw = (json.dumps(result, indent=2, allow_nan=False)+"\n").encode()
    need(len(raw) <= 2*2**20, "Bounded Python profile report required")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream: stream.write(raw)
    print(json.dumps(dict(output=str(output), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())))


if __name__ == "__main__":
    main()
