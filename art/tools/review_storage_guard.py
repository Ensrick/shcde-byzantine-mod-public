"""Reserve disk headroom before local review PNG loops; never remove art assets."""
from __future__ import annotations

import importlib.util
from pathlib import Path

MAX_GENERATION_BYTES = 1024 ** 3


def _load_guard():
    path = Path(__file__).resolve().parents[2] / 'runtime/preview/tools/storage_retention.py'
    spec = importlib.util.spec_from_file_location('_byzantine_storage_retention', path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Missing review storage guard: {path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_review_frames(width, height, count, *, accumulated_bytes=0):
    """Return cumulative reserved bytes; refuse a >1 GiB PNG generation before writing.

    Reserve raw RGBA bytes plus PNG scanline/compression overhead. Existing source
    scenes, receipts and rendered files remain untouched on every refusal.
    """
    values = (width, height, count, accumulated_bytes)
    if any(isinstance(v, bool) or not isinstance(v, int) for v in values):
        raise ValueError('Review dimensions/count/accounting must be integers')
    if min(width, height, count) <= 0 or accumulated_bytes < 0:
        raise ValueError('Review dimensions/count must be positive')
    required = (width * height * 4 * count * 105 + 99) // 100 + 65536 * count
    total = accumulated_bytes + required
    if total > MAX_GENERATION_BYTES:
        raise RuntimeError('Review PNG generation exceeds the 1 GiB storage budget; reduce samples or views')
    _load_guard().preflight(required / (1024 ** 3))
    return total
