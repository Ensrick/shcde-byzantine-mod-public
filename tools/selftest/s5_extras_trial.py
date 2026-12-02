"""Invoke the sealed extras transaction only for its live maintained runner."""
import ctypes
from ctypes import wintypes as win
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time


def require(ok, text):
    if not ok:
        raise RuntimeError(text)


def read_limited(path, limit):
    with path.open("rb") as stream:
        result = stream.read(limit + 1)
    require(len(result) <= limit, "Runner input exceeds its extent")
    return result


def load_kernel(file, expected):
    require(hashlib.sha256(read_limited(file, 64 << 10)).hexdigest() == expected, "Transaction kernel hash changed")
    spec = importlib.util.spec_from_file_location("s5_extras_trial_files", file)
    value = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = value
    spec.loader.exec_module(value)
    return value


class RunnerOwner:
    def __init__(self, pid, file_time):
        self.kernel = ctypes.WinDLL("kernel32.dll", use_last_error=True)
        self.kernel.OpenProcess.argtypes = (win.DWORD, win.BOOL, win.DWORD)
        self.kernel.OpenProcess.restype = win.HANDLE
        self.kernel.GetProcessTimes.argtypes = (win.HANDLE, *(ctypes.POINTER(win.FILETIME) for _ in range(4)))
        self.kernel.GetProcessTimes.restype = win.BOOL
        self.kernel.WaitForSingleObject.argtypes = (win.HANDLE, win.DWORD)
        self.kernel.WaitForSingleObject.restype = win.DWORD
        self.kernel.CloseHandle.argtypes = (win.HANDLE,)
        self.kernel.CloseHandle.restype = win.BOOL
        self.handle = self.kernel.OpenProcess(0x00101000, False, pid)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            times = [win.FILETIME() for _ in range(4)]
            if not self.kernel.GetProcessTimes(self.handle, *(ctypes.byref(t) for t in times)):
                raise ctypes.WinError(ctypes.get_last_error())
            created = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
            require(created == file_time, "Runner PID creation changed")
            self.require_live()
        except Exception:
            self.close()
            raise

    def require_live(self):
        require(self.kernel.WaitForSingleObject(self.handle, 0) == 258, "Runner handle is no longer live")

    def close(self):
        self.kernel.CloseHandle(self.handle)


class ProcessEntry(ctypes.Structure):
    # Windows SDK PROCESSENTRY32W, including the pointer-width heap identifier.
    _fields_ = [
        ("dwSize", win.DWORD), ("cntUsage", win.DWORD), ("th32ProcessID", win.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", win.DWORD),
        ("cntThreads", win.DWORD), ("th32ParentProcessID", win.DWORD), ("pcPriClassBase", win.LONG),
        ("dwFlags", win.DWORD), ("szExeFile", win.WCHAR * 260),
    ]


class ProcessNames:
    def __init__(self, kernel):
        self.kernel = kernel
        kernel.CreateToolhelp32Snapshot.argtypes = (win.DWORD, win.DWORD)
        kernel.CreateToolhelp32Snapshot.restype = win.HANDLE
        kernel.Process32FirstW.argtypes = (win.HANDLE, ctypes.POINTER(ProcessEntry))
        kernel.Process32FirstW.restype = win.BOOL
        kernel.Process32NextW.argtypes = (win.HANDLE, ctypes.POINTER(ProcessEntry))
        kernel.Process32NextW.restype = win.BOOL

    def require_no_game(self):
        snapshot = self.kernel.CreateToolhelp32Snapshot(0x00000002, 0)  # TH32CS_SNAPPROCESS
        if not snapshot or snapshot == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            entry = ProcessEntry()
            entry.dwSize = ctypes.sizeof(entry)
            if not self.kernel.Process32FirstW(snapshot, ctypes.byref(entry)):
                raise ctypes.WinError(ctypes.get_last_error())
            count = 0
            saw_self = False
            while True:
                count += 1
                require(count <= 4096, "Process name snapshot exceeds its bound")
                saw_self |= entry.th32ProcessID == os.getpid()
                require(entry.szExeFile.casefold() != "stronghold crusader definitive edition.exe",
                        "A foreign Stronghold process is active")
                if not self.kernel.Process32NextW(snapshot, ctypes.byref(entry)):
                    error = ctypes.get_last_error()
                    if error != 18:  # ERROR_NO_MORE_FILES
                        raise ctypes.WinError(error)
                    break
            require(saw_self, "Process name snapshot is incomplete")
        finally:
            self.kernel.CloseHandle(snapshot)


def main():
    require(len(sys.argv) == 1, "Runner bridge accepts only its bounded stdin binding")
    payload = sys.stdin.buffer.read(16385)
    require(len(payload) <= 16384, "Oversized runner envelope")
    data = json.loads(payload.decode("utf-8-sig"))
    action = data["action"]
    require(action in ("apply", "recover"), "Unknown profile action")
    game, run, machine = (Path(data[k]) for k in ("game", "run", "machineLock"))
    fixture = data["fixture"]
    if fixture is True:
        temp = Path(os.environ["TEMP"])
        require(game.is_relative_to(temp) and run.is_relative_to(temp) and machine.is_relative_to(temp),
                "Fixture operations are restricted to the owned temp location")
    else:
        require(fixture is False and game == Path(r"D:\SHCDE-rig\game")
                and machine == Path(os.environ["ProgramData"]) / "ByzantineSelfTest/runner.lock",
                "Expected the one fixed D rig and maintained machine lock")
    require(game.name == "game", "Unexpected rig game leaf")
    token = os.environ.pop("BYZ_S5_EXTRAS_TRIAL_TOKEN", "")
    package = Path(__file__).resolve().parent
    local = load_kernel(package / "s5_extras_trial_files.py", data["kernelSha256"])
    for p in (game, run, machine.parent):
        local.directory_chain(p)
    plan_file = Path(data["planPath"])
    if fixture:
        require(plan_file.is_relative_to(Path(os.environ["TEMP"])), "Fixture plan escaped temp")
    else:
        require(plan_file == package / "s5_extras_trial_plan.json", "Expected the frozen extras plan")
    local.directory_chain(plan_file.parent)
    local.kind(plan_file)
    plan = local.TrialPlan(read_limited(plan_file, 32 << 10))
    require(plan.extras_only and plan.sha256 == data["planSha256"], "Wrong extras plan identity")
    state_file = run / "run-state.json"
    local.kind(state_file)
    state = json.loads(read_limited(state_file, 1 << 20))
    stored = state["S5ExtrasTrial"]
    require(state["Token"] == token and state["LockSession"] == data["session"]
            and state["RunId"] == data["runId"] and Path(state["Run"]) == run
            and state["RunnerPid"] == data["runnerPid"] and stored["PlanSha256"] == plan.sha256
            and Path(stored["Game"]) == game and stored["Closure"] == "pending"
            and (action != "recover" or stored["NativeRestoreComplete"] is True),
            "Trial does not match the runner's durable state")
    sidecar = machine.with_name(machine.name + ".json")
    local.kind(sidecar)
    receipt = json.loads(read_limited(sidecar, 16 << 10))
    require(receipt["released"] is False and receipt["pid"] == data["runnerPid"]
            and Path(receipt["run"]) == run and Path(receipt["gamePath"]) == game
            and receipt["role"] in ("run", "recover"), "The machine runner witness is foreign")
    parent = RunnerOwner(data["runnerPid"], data["runnerFileTimeUtc"])
    census = ProcessNames(parent.kernel)
    last_process_check = None

    def quiet():
        nonlocal last_process_check
        parent.require_live()
        for path in ("state/ACTIVE_RUN.json", "state/PAUSE", "parked/apishared-before-rc"):
            try:
                (game.parent / path).lstat()
            except FileNotFoundError:
                continue
            raise RuntimeError("The legacy rig is active, paused or substituted")
        now = time.monotonic()
        if last_process_check is None or now - last_process_check >= 0.15:
            census.require_no_game()
            last_process_check = now

    try:
        owner = local.TrialFiles(plan, None, game.parent, data["runId"],
                                 local.InstallLease(game, data["session"], token), quiet)
        require(owner.stage.name == stored["ParkName"], "Derived park path differs from runner binding")
        if action == "apply":
            owner.apply()
            outcome = "applied"
        else:
            outcome = owner.recover()
        print(json.dumps({"schema": "byz-selftest-s5-extras-operation/1", "action": action,
                          "outcome": outcome, "planSha256": plan.sha256, "parkedFiles": 37}))
    finally:
        parent.close()


if __name__ == "__main__":
    main()
