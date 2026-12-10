"""Observe one scalar from a source-pinned original TiledCapture film."""

import ast
import hashlib
from pathlib import Path
from types import CodeType, FunctionType, SimpleNamespace

from original_facing_group import GROUPS
from phase1_team_observer import FILM_EXTENTS, FILM_GROUPS, PhaseOneTeamObserver


ROOT = Path(__file__).resolve().parents[2]
FROZEN_TILE = ROOT / "art/cataphract/production/full_variants_20261028/tiled_capture.py"
FROZEN_SHA256 = "2a6df2e503c6e8fe7c597d13c66eaea940e28cc01cdd811b53a492cd1d919d72"


def original_method_code(module_code):
    code = module_code
    for name in ("TiledCapture", "batch"):
        matches = [item for item in code.co_consts if isinstance(item, CodeType) and item.co_name == name]
        if len(matches) != 1:
            raise ValueError("Expected the exact original TiledCapture.batch definition")
        code = matches[0]
    return code


def instrumented_batch(original, before_render, receive_fields):
    """Compile only the original method with two local observation calls."""
    if Path(original.__code__.co_filename).resolve() != FROZEN_TILE.resolve():
        raise ValueError("Original batch is from a different path")
    with FROZEN_TILE.open("rb") as stream:
        source = stream.read(64 * 1024 + 1).replace(b"\r\n", b"\n")
    if len(source) > 64 * 1024 or hashlib.sha256(source).hexdigest() != FROZEN_SHA256:
        raise ValueError("Frozen tile source no longer matches the observer")
    filename = original.__code__.co_filename
    tree = ast.parse(source, filename)
    compiled = compile(tree, filename, "exec", dont_inherit=True)
    if original.__code__ != original_method_code(compiled):
        raise ValueError("Loaded original batch differs from the pinned method")
    klass = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "TiledCapture")
    method = next(node for node in klass.body if isinstance(node, ast.FunctionDef) and node.name == "batch")
    body = method.body
    begin = next(i for i, node in enumerate(body) if ast.unparse(node) == "bpy.ops.render.render()")
    field = next(i for i, node in enumerate(body)
                 if ast.unparse(node) == "team_field = array('team')[:, :, 0]")
    reader = next(node for node in body if isinstance(node, ast.FunctionDef) and node.name == "array")
    path_read = reader.body[0]
    reader.body[0] = ast.copy_location(ast.parse("path = _cat_exr_leaf(self.scratch, name)").body[0], path_read)
    observe = ast.parse("_cat_observe(width, height, rgba, aid, weight, team_field)").body[0]
    before = ast.parse("_cat_before_render(width, height, boxes, packing)").body[0]
    body.insert(field + 1, ast.copy_location(observe, body[field]))
    body.insert(begin, ast.copy_location(before, body[begin]))
    scoped = dict(original.__globals__, _cat_observe=receive_fields, _cat_before_render=before_render,
                  _cat_exr_leaf=unique_exr_leaf)
    compiled = compile(ast.fix_missing_locations(tree), filename, "exec", dont_inherit=True)
    return FunctionType(original_method_code(compiled), scoped, "observed_original_batch")


def unique_exr_leaf(scratch, name):
    if name not in ("rgba", "z", "zaid", "weight", "team"):
        raise ValueError("Unknown stock render field")
    paths = iter(scratch.glob(f"current_{name}_*.exr"))
    path = next(paths, None)
    if (path is None or next(paths, None) is not None or path.resolve().parent != scratch.resolve()
            or path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 16 * 2**20):
        raise ValueError(f"Expected one bounded owned stock EXR field for {name}")
    return path


def capture_original_film(cap, np, entry, *, before_sampling):
    """Use the exact original render and EXR decode inside its reviewed owner."""
    from hybrid_batch import inventory_cases, staged

    frozen = staged.efficient.speed_capture.cache.frozen
    original = frozen.TiledCapture.batch
    cycles = cap.s.cycles
    if (entry not in FILM_EXTENTS or not callable(before_sampling)
            or type(cap.phase) is not int or cap.phase != 1 or cap.item["action"] != "lance_walk"
            or type(cap).batch is not original or cap.mask_mode != "native"
            or cap.s.render.engine != "CYCLES" or cap.s.render.threads_mode != "FIXED"
            or cap.s.render.threads != 2 or cycles.device != "GPU"
            or cycles.samples != 64 or cycles.seed != 0 or cycles.use_animated_seed
            or cycles.use_denoising or cycles.use_adaptive_sampling):
        raise ValueError("Exact original lance_walk frame 1 native capture required")
    cases = tuple(key for key in cap.cases if not key.startswith("shadow_"))
    if len(cases) != 74 or cases != tuple(inventory_cases()):
        raise ValueError("Original case order differs from the production inventory")
    face, group = int(entry[-1]), FILM_GROUPS[entry]
    first, last = GROUPS[group]
    keys = cases[first:last]
    target = entry.removesuffix(f"__face_{face}")
    if len(keys) != 30 or target not in keys:
        raise ValueError("Target is outside its exact 30-context original group")
    size = FILM_EXTENTS[entry]
    observer = None
    observed = False

    def before_render(width, height, boxes, packing):
        nonlocal observer
        if (width, height) != size or observer is not None:
            raise ValueError("Original film extent or render count changed")
        plan = SimpleNamespace(width=width, height=height, placements=((entry, *packing[target]),))
        observer = PhaseOneTeamObserver(entry, plan, {entry: boxes[target]}, np,
                                        action="lance_walk", source_frame=cap.phase)
        if next(iter(cap.scratch.glob("current_*.exr")), None) is not None:
            raise ValueError("Original film requires fresh EXR scratch")
        before_sampling()

    def receive_fields(width, height, rgba, aid, weight, team):
        nonlocal observed
        if observer is None or observed or (width, height) != size:
            raise ValueError("Original film field receipt differs from its admission")
        fields = tuple(value.view() for value in (rgba, aid, weight, team))
        for value in fields:
            value.flags.writeable = False
        observer.observe(SimpleNamespace(**dict(zip(("rgba", "aid", "weight", "team"), fields))))
        observed = True

    import bpy

    batch = instrumented_batch(original, before_render, receive_fields)
    with bpy.context.temp_override(scene=cap.s, view_layer=cap.s.view_layers[0]):
        records = batch(cap, list(keys), face)
    try:
        if (not observed or observer is None or tuple(records) != keys
                or next(iter(cap.scratch.glob("current_*.exr")), None) is not None):
            raise ValueError("Original film did not return its complete context group")
        packet, info, _ = records[target]
        if (info["case"], info["phase"], info["facing"], info["batch_count"], info["tile_wh"]) != (
                target, 1, face, 30, list(size)):
            raise ValueError("Original target packet metadata differs from its film")
        return dict(sample=observer.finish(packet), facing=face, group=group,
                    width=size[0], height=size[1], quality_credit=False, bank_credit=False), packet
    finally:
        records.clear()
