"""Sleeping source-only fixture for an externally measured 128-MiB Windows Job.

This never qualifies real admission, Blender, assets, a GPU, or memory pressure.
Explicit payloads are 64 KiB in the host and 16 KiB in its single leaf. Python
and stdlib overhead must be measured by the external Job qualification runner.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid


HOST_PAYLOAD_BYTES = 64 * 1024
LEAF_PAYLOAD_BYTES = 16 * 1024
NATURAL_SECONDS = 3.0
STOP_CASE_SECONDS = 20.0
RECEIPTS = ("FIXTURE_STARTED.json", "FIXTURE_COMPLETE.json", "FIXTURE_FAILURE.json")
SCOPE = (
    "Synthetic sleeping fixture only. External Job measurements are required; "
    "this is not real 16-GiB admission or Blender/asset/GPU/pressure evidence."
)


def atomic_new_json(path, value):
    """Publish one small new receipt; Windows rename refuses an existing target."""
    data = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")
    if len(data) > 16 * 1024:
        raise ValueError("Fixture receipt exceeds its 16-KiB source bound")
    pending = path.with_name("." + path.name + "." + uuid.uuid4().hex + ".tmp")
    owns_pending = False
    try:
        with pending.open("xb") as stream:
            owns_pending = True
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # Windows os.rename is atomic on this volume and never replaces a file.
        os.rename(pending, path)
    finally:
        # Only this call's exclusively created temporary name is disposable.
        if owns_pending and pending.exists():
            pending.unlink()


def process_identity(child=None):
    """Query our pseudo-handle or this child's retained Popen handle only."""
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    declarations = {
        "GetCurrentProcess": ([], wintypes.HANDLE),
        "GetProcessId": ([wintypes.HANDLE], wintypes.DWORD),
        "QueryFullProcessImageNameW": (
            [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)],
            wintypes.BOOL,
        ),
        "GetProcessTimes": (
            [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4,
            wintypes.BOOL,
        ),
        "GetPriorityClass": ([wintypes.HANDLE], wintypes.DWORD),
    }
    for name, (arguments, result) in declarations.items():
        function = getattr(kernel, name)
        function.argtypes = arguments
        function.restype = result

    if child is None:
        handle = kernel.GetCurrentProcess()
        expected_pid = os.getpid()
    else:
        handle_value = getattr(child, "_handle", None)
        if handle_value is None or int(handle_value) <= 0:
            raise RuntimeError("Original retained Popen handle unavailable")
        handle = wintypes.HANDLE(int(handle_value))
        expected_pid = child.pid

    def checked(value, operation):
        if not value:
            raise ctypes.WinError(ctypes.get_last_error(), operation)
        return value

    pid = checked(kernel.GetProcessId(handle), "GetProcessId fixture handle")
    # A 4-KiB image buffer also keeps the leaf's explicit scratch small.
    size = wintypes.DWORD(2048)
    image = ctypes.create_unicode_buffer(size.value)
    checked(kernel.QueryFullProcessImageNameW(handle, 0, image, ctypes.byref(size)),
            "QueryFullProcessImageNameW fixture handle")
    stamps = [wintypes.FILETIME() for _ in range(4)]
    checked(kernel.GetProcessTimes(handle, *[ctypes.byref(stamp) for stamp in stamps]),
            "GetProcessTimes fixture handle")
    executable = Path(sys.executable).resolve()
    if pid != expected_pid or Path(image.value).resolve() != executable:
        raise RuntimeError("Fixture handle identity differs from its expected process/executable")
    identity = dict(
        pid=pid,
        exe=str(executable),
        creation_filetime=(stamps[0].dwHighDateTime << 32) | stamps[0].dwLowDateTime,
    )
    if child is not None:
        priority = checked(kernel.GetPriorityClass(handle), "GetPriorityClass retained fixture handle")
        if priority != subprocess.BELOW_NORMAL_PRIORITY_CLASS:
            raise RuntimeError("Fixture child priority is not BelowNormal")
        identity.update(priority="BelowNormal", retained_handle_value=int(handle_value),
                        authority="Original subprocess.Popen._handle from this launch; no PID reacquisition",
                        job_membership_verified_here=False)
    return identity


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--nonce", required=True)
    parser.add_argument("--case", choices=("natural", "cancel", "stale"), required=True)
    parser.add_argument("--leaf", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if os.name != "nt":
        raise RuntimeError("This fixture is Windows-only")
    if not args.out.is_absolute() or re.fullmatch(r"[0-9a-fA-F]{32}", args.nonce) is None:
        raise ValueError("An absolute output directory and exact 32-hex nonce are required")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any((out / name).exists() for name in RECEIPTS):
        raise FileExistsError("Preserve existing fixture receipts; use a fresh output")
    if not args.leaf and (out / "leaf").exists():
        raise FileExistsError("Preserve existing child output; use a fresh output")

    payload = bytearray(LEAF_PAYLOAD_BYTES if args.leaf else HOST_PAYLOAD_BYTES)
    for offset in range(0, len(payload), 4096):
        payload[offset] = 1
    common = dict(
        schema="lord_r43_tiny_job_fixture/1",
        nonce=args.nonce,
        pid=os.getpid(),
        parent_pid=os.getppid(),
        identity=process_identity(),
        mode=args.case,
        role="leaf" if args.leaf else "host",
        explicit_payload_bytes=len(payload),
        payload_excludes_interpreter_and_stdlib=True,
        real_admission=False,
        measured_128mib_job_verified_here=False,
        scope=SCOPE,
    )
    child = None
    child_record = {}
    try:
        if not args.leaf:
            command = [str(Path(sys.executable).resolve()), "-B", str(Path(__file__).resolve()),
                       "--leaf", "--out", str(out / "leaf"), "--nonce", args.nonce,
                       "--case", args.case]
            child = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                shell=False,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
            )
            child_record = dict(command=command, identity=process_identity(child),
                                breakaway_requested=False, job_inheritance="Expected; external runner must verify")
        atomic_new_json(out / "FIXTURE_STARTED.json", dict(
            common, status="STARTED_SYNTHETIC_FIXTURE", child=child_record,
            observed_unix_seconds=time.time(),
        ))
        if args.leaf:
            time.sleep(1.0 if args.case == "natural" else STOP_CASE_SECONDS)
        elif args.case == "natural":
            remaining = NATURAL_SECONDS - (time.monotonic() - started)
            if remaining <= 0:
                raise TimeoutError("Natural fixture exceeded its three-second work deadline")
            code = child.wait(timeout=remaining)
            if code != 0:
                raise RuntimeError("Own fixture leaf exited with code " + str(code))
            if time.monotonic() - started >= NATURAL_SECONDS:
                raise TimeoutError("Natural fixture completed after its three-second work deadline")
        else:
            time.sleep(STOP_CASE_SECONDS)
            raise TimeoutError("Expected external host/Job stop was not observed within twenty seconds")
        atomic_new_json(out / "FIXTURE_COMPLETE.json", dict(
            common, status="COMPLETED_SYNTHETIC_FIXTURE", child=child_record,
            child_exit_code=None if child is None else child.returncode,
            elapsed_seconds=time.monotonic() - started,
        ))
        return 0
    except BaseException as error:
        cleanup = dict(only_original_popen_handle=True, child_stopped=False)
        if child is not None:
            try:
                if child.poll() is None:
                    child.kill()
                    cleanup["child_stopped"] = True
                cleanup["child_exit_code"] = child.wait(timeout=3.0)
            except BaseException as cleanup_error:
                cleanup["error"] = repr(cleanup_error)[:1024]
        try:
            atomic_new_json(out / "FIXTURE_FAILURE.json", dict(
                common, status="FAILED_SYNTHETIC_FIXTURE", child=child_record,
                failure=repr(error)[:2048], cleanup=cleanup,
                elapsed_seconds=time.monotonic() - started,
            ))
        except BaseException:
            pass  # Preserve any existing receipt and the original exception.
        raise


if __name__ == "__main__":
    raise SystemExit(main())
