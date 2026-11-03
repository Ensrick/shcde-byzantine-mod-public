"""Explicit opt-in metadata qualification and immutable oracle bookends.

Read and validate before asset imports. Activate only after prepared data is a
HIT; finish after the original image/source bookends, even on constructor error.
No pixels, image properties or retained encoded buffers are owned here.
"""
import hashlib
import json
import os
from pathlib import Path
import re

from native_image_metadata import NativeImageMetadataScope, QualifiedMetadata
import image_headers

MAX_JSON = 16 * 1024**2


def read_reference(path):
    before = path.stat()
    if not 0 < before.st_size <= MAX_JSON:
        raise ValueError("Bounded metadata oracle JSON required")
    with path.open("rb") as stream:
        raw = stream.read(MAX_JSON + 1)
    after = path.stat()
    if (len(raw) != before.st_size or len(raw) > MAX_JSON
            or (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)):
        raise ValueError("Metadata oracle changed during bounded read")
    return json.loads(raw), dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


class MetadataOption:
    def __init__(self, reference, *, work_root):
        self.enabled, self.scope = reference is not None, None
        self.files, self.bookends, self.catalog = {}, [], None
        if not self.enabled:
            return
        path, work_root = Path(reference).resolve(), Path(work_root).resolve()
        if path == work_root or not path.is_relative_to(work_root) or path.name != "ORACLE.json":
            raise ValueError("Original ORACLE.json under project work is required")
        oracle, initial = read_reference(path)
        result_path = path.with_name("RESULT.json")
        result, result_initial = read_reference(result_path)
        if (not re.fullmatch("[0-9a-f]{40}", oracle.get("source_ref", ""))
                or result.get("execution_inputs", {}).get("source_ref") != oracle["source_ref"]
                or result.get("close_errors") != [] or result.get("error") is not None
                or result.get("render_calls") != 0 or result.get("installed") is not False
                or result.get("inventory", {}).get("roles") != dict(core=12, horse=6, shield=60)):
            raise ValueError("Complete original unmodified metadata oracle proof required")
        self.catalog = QualifiedMetadata.from_oracle(oracle, result)
        self.files = {path: initial, result_path: result_initial}
        self.source_ref = oracle["source_ref"]

    def verify_references(self, stage):
        if not self.enabled:
            return
        current = {path: read_reference(path)[1] for path in self.files}
        if current != self.files:
            raise RuntimeError("Qualified metadata oracle bytes changed: " + stage)
        self.bookends.append(dict(stage=stage, unchanged=True))

    def activate(self, native, image_class, *, decoder, identity, native_path, image_path):
        if not self.enabled:
            return
        if self.scope is not None:
            raise RuntimeError("Metadata option is single-use")
        if tuple(decoder) != self.catalog.decoder:
            raise RuntimeError("Qualified metadata decoder build differs")
        for function, path in ((native.sha_image, native_path), (image_class.image, image_path)):
            if Path(function.__code__.co_filename).resolve() != Path(path).resolve():
                raise RuntimeError("Original native metadata functions required")
        self.verify_references("before_constructor")
        self.scope = NativeImageMetadataScope(native, image_class, image_headers, self.catalog,
                                             decoder=decoder, identity=identity)
        self.scope.__enter__()

    def finish(self):
        failures = []
        try:
            self.verify_references("after_source_and_image_bookends")
        except Exception as error:
            failures.append(error)
        finally:
            if self.scope is not None and self.scope.active:
                try:
                    self.scope.__exit__(None, None, None)
                except Exception as error:
                    failures.append(error)
        if failures:
            raise ExceptionGroup("Qualified metadata close failed", failures)

    def report(self):
        return dict(enabled=self.enabled, source_ref=getattr(self, "source_ref", None),
            reference_files={str(path): dict(value) for path, value in self.files.items()},
            reference_bookends=list(self.bookends),
            qualified_interpretations=len(self.catalog.keys) if self.catalog else 0,
            qualified_payloads=len(self.catalog.dimensions) if self.catalog else 0,
            scope=self.scope.report() if self.scope else None,
            renderer_or_runtime_promoted=False)

    def publish(self, path):
        """Durable compact oracle pins before assets, refreshed after close."""
        raw = json.dumps(self.report(), indent=2, allow_nan=False).encode("utf-8")
        if len(raw) > 64*1024:
            raise RuntimeError("Metadata option receipt exceeds64KiB")
        path = Path(path)
        temporary = path.with_name(path.name + ".tmp")
        with temporary.open("wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
