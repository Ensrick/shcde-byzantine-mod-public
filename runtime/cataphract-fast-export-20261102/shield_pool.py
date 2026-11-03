"""Default-OFF experimental pristine shield source for the unchanged pool.

The strict full-source numeric comparison remains FAILED on 36 phase96 UV
values. This adapter qualifies neither renderer fields nor a production export.
Only the enabled factory imports the shield source adapter; all native execution
must remain behind the caller's existing START, memory and process guards.
"""
import copy
import json
import time

SOURCE_OK = "original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged"
NUMERIC_STATUS = "FAILED_STRICT_PHASE96_UV36"


def _primitive(value):
    text = json.dumps(value, allow_nan=False)
    if len(text.encode("utf-8")) > 64*1024:
        raise RuntimeError("Experimental shield pool receipt exceeds64KiB")
    return json.loads(text)


def _error_text(error):
    try:
        return repr(error)[:4096]
    except BaseException:
        return type(error).__name__


def _capture_class(batch):
    """Compose existing constructors; no pool render/geometry method is replaced."""
    from shield_library_cache import capture_class
    source = capture_class(batch.full_capture_class(batch.staged), batch.bpy, enabled=True)
    native_verify = batch.staged.native.verify
    library = batch.staged.efficient.speed_capture.cache

    class ExperimentalPristinePool(batch._Pool, source):
        full_source = True

        def __init__(self, *args, **kwargs):
            self._shield_metrics = dict(constructor_seconds=0., verify_seconds=0.,
                pool_close_seconds=0., cache_close_seconds=0., original_source_verify_seconds=0.)
            self._shield_last_close = None
            self._shield_successful_close = None
            started = time.monotonic()
            try:
                super().__init__(*args, **kwargs)
            finally:
                self._shield_metrics["constructor_seconds"] = time.monotonic()-started

        def _shield_image_scope(self):
            return library.policy.ScopedImageBuffers(library.frozen.n, library.Images)

        def verify(self):
            started = time.monotonic()
            try:
                # Full.verify has its existing inner scope. The outer scope
                # covers _Pool shader checks and the pristine-master seals too.
                with self._shield_image_scope():
                    return super().verify()
            finally:
                self._shield_metrics["verify_seconds"] += time.monotonic()-started

        def shield_library_status(self):
            return _primitive(dict(mode="pristine", enabled=True, experimental=True,
                status="EXPERIMENTAL_UNQUALIFIED", strict_source_numeric_status=NUMERIC_STATUS,
                quality_equivalence_verified=False, cache=self.shield_cache.report(),
                timings=self._shield_metrics, cleanup=self._shield_last_close))

        def close(self):
            """Bookends belong to caller; never remove masters before pool close."""
            if self._shield_successful_close is not None:
                # No cache/RNA access after a successful close.
                return dict(copy.deepcopy(self._shield_successful_close), already_closed=True)
            receipt = dict(complete=False, already_closed=False, experimental=True,
                strict_source_numeric_status=NUMERIC_STATUS, quality_equivalence_verified=False,
                errors=[])
            stage = "pool_close"
            primary = None
            try:
                started = time.monotonic()
                try:
                    receipt["pool"] = _primitive(super().close())
                finally:
                    self._shield_metrics["pool_close_seconds"] += time.monotonic()-started
                if receipt["pool"].get("complete") is not True:
                    raise RuntimeError("Experimental shield pool close did not release pool IDs")
                stage = "cache_close"
                started = time.monotonic()
                try:
                    with self._shield_image_scope():
                        receipt["shield_cache"] = _primitive(self.shield_cache.close())
                finally:
                    self._shield_metrics["cache_close_seconds"] += time.monotonic()-started
                if (receipt["shield_cache"].get("closed") is not True
                        or receipt["shield_cache"].get("owned_master_ids") != 0):
                    raise RuntimeError("Experimental shield source masters remain after close")
                stage = "original_source_verify"
                started = time.monotonic()
                try:
                    with self._shield_image_scope():
                        receipt["original_source_guard"] = _primitive(native_verify(self))
                finally:
                    self._shield_metrics["original_source_verify_seconds"] += time.monotonic()-started
                if receipt["original_source_guard"].get(SOURCE_OK) is not True:
                    raise RuntimeError("Original source preservation not established after shield close")
                receipt.update(complete=True, remaining_owned_ids=receipt["pool"].get("remaining_owned_ids"),
                               timings=copy.deepcopy(self._shield_metrics))
                self._shield_successful_close = _primitive(receipt)
                return copy.deepcopy(self._shield_successful_close)
            except BaseException as error:
                # Keep the primary exception/type/traceback; diagnostics cannot
                # replace it with a later cleanup or serialization exception.
                primary = error
                receipt["errors"].append(dict(stage=stage, error=_error_text(error)))
                receipt["timings"] = copy.deepcopy(self._shield_metrics)
                raise
            finally:
                try:
                    self._shield_last_close = _primitive(receipt)
                except BaseException as diagnostic_error:
                    self._shield_successful_close = None
                    self._shield_last_close = dict(complete=False, experimental=True,
                        errors=receipt["errors"], diagnostic_error=_error_text(diagnostic_error))
                    if primary is None:
                        raise

    return ExperimentalPristinePool


def create_capture(item, scratch, *, enabled=False, full_inventory=False, **kwargs):
    if type(enabled) is not bool or type(full_inventory) is not bool:
        raise ValueError("Explicit experimental shield/full-inventory modes required")
    if enabled and not full_inventory:
        raise ValueError("Pristine shield pool requires full inventory")
    import hybrid_batch
    if not enabled:
        return hybrid_batch.create_capture(item, scratch, full_inventory=full_inventory, **kwargs)
    return _capture_class(hybrid_batch)(item, scratch, **kwargs)
