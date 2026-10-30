"""Compose reviewed cleanup and unchanged-write policies; no new render math."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


writes = load('cat_speed_unchanged_writes', HERE/'redundant_writes.py')
speed_capture = load('cat_speed_bulk_capture', HERE/'speed_capture.py')
assert Path(writes.__file__).resolve() == HERE/'redundant_writes.py'
assert Path(speed_capture.__file__).resolve() == HERE/'speed_capture.py'
UnchangedWritesMixin = writes.UnchangedWritesMixin


class LowMemoryCapture(UnchangedWritesMixin, speed_capture.LowMemoryCapture):
    pass
