// tools/selftest/HiddenDesktopProcess.cs
//
// PROVENANCE: copied from CrusaderDEHandicap branch hc/support, commit 56c9488
//   (scripts/HiddenDesktopProcess.cs, "test_headless.ps1: MainWindowHandle kill check; run in the foreground",
//   2026-10-12), whose own pattern is skyrim-mod-assistant/audit/QuietWorker.cs. Extended here for the Byzantine
//   self-test runner (tools/selftest/run_headless.ps1):
//   - a job memory cap (JOB_OBJECT_LIMIT_JOB_MEMORY, which limits COMMITTED memory) and PeakJobMemoryUsed read back:
//     an older note (2026-10-12) said a batch-mode run commits about 30 GB; that was inferred, never measured. Since 2026-10-13 the runner sizes
//     the cap from the system's commit headroom (AvailableCommitBytes) and protects physical RAM with its
//     available-RAM kill floor: sizing it from available PHYSICAL RAM gave a 6.5 GB commit cap that killed the game
//     while it created the editor map (run-20261013-011246 unity.log:12441, 12469); PeakWorkingSetBytes reports the
//     game's physical peak next to it;
//   - an explicit environment block for the child (SteamAppId, SteamGameId, BYZ_SELFTEST_RUN) instead of changing
//     the runner's own environment;
//   - descendant processes found by a Toolhelp snapshot in addition to the job's list: the game starts a Chromium
//     child and a hidden Unity.BatchModeWindow even in batch mode, and an owned-PID MainWindowHandle check alone
//     misses child windows (memory note 2026-10-12);
//   - the available physical memory and commit headroom, for the runner's memory kill floors; a native watchdog
//     (a 100 ms timer started once the job exists, before the game's thread is resumed) ends the JOB when either
//     falls under its floor and records why (WatchdogReason): the runner's 250 ms poll is the second layer, and it
//     stalls while the runner writes to disk or starts a py child, while the commit cap can exceed physical RAM
//     (review 2026-10-13);
//   - the summed current working set of the run's processes (JobWorkingSetBytes): the job also holds a Chromium
//     child, so the game's own peak working set is not the run's physical footprint (review 2026-10-13);
//   - the runner's own window station and desktop (CurrentStationAndDesktop): EnumWindows only sees the calling
//     thread's desktop, so the window watch is valid only when the runner itself runs on WinSta0\Default (a
//     detached runner started through WMI must be checked, review 2026-10-12).
//
// PURPOSE (unchanged): start the game so that no window can reach the user's screen:
//   - on a private desktop created for the run (CreateDesktop, never switched to): any window the game or a child
//     process (a crash handler, a dialog) creates exists only there;
//   - suspended until it belongs to a job object with KILL_ON_JOB_CLOSE, so the whole process tree ends with the
//     runner and no child starts before ownership is set; DIE_ON_UNHANDLED_EXCEPTION suppresses the Windows Error
//     Reporting dialog (shown by a service, so not on the private desktop);
//   - at below-normal priority.
//
using System;
using System.Collections;
using System.Collections.Generic;
using System.ComponentModel;
using System.Globalization;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;

public sealed class HiddenDesktopProcess : IDisposable
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct Startup
    {
        public int cb;
        public string reserved, desktop, title;
        public uint x, y, width, height, xchars, ychars, fill, flags;
        public short show, reservedSize;
        public IntPtr reservedPointer, input, output, error;
    }
    [StructLayout(LayoutKind.Sequential)] struct ProcessInfo { public IntPtr process, thread; public uint pid, tid; }
    [StructLayout(LayoutKind.Sequential)]
    struct BasicLimits
    {
        public long processTime, jobTime;
        public uint flags;
        public UIntPtr minWorkingSet, maxWorkingSet;
        public uint activeProcesses;
        public UIntPtr affinity;
        public uint priority, scheduling;
    }
    [StructLayout(LayoutKind.Sequential)] struct IoCounters { public ulong readOps, writeOps, otherOps, readBytes, writeBytes, otherBytes; }
    [StructLayout(LayoutKind.Sequential)]
    struct ExtendedLimits
    {
        public BasicLimits basic;
        public IoCounters io;
        public UIntPtr processMemory, jobMemory, peakProcessMemory, peakJobMemory;
    }
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct ProcessEntry32
    {
        public uint size, usage, pid;
        public IntPtr defaultHeap;
        public uint module, threads, parentPid;
        public int priority;
        public uint flags;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string exe;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct MemoryStatusEx
    {
        public uint length, load;
        public ulong totalPhys, availPhys, totalPageFile, availPageFile, totalVirtual, availVirtual, availExtendedVirtual;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct ProcessMemoryCounters
    {
        public uint cb, pageFaultCount;
        public UIntPtr peakWorkingSetSize, workingSetSize, quotaPeakPagedPoolUsage, quotaPagedPoolUsage, quotaPeakNonPagedPoolUsage, quotaNonPagedPoolUsage, pagefileUsage, peakPagefileUsage;
    }
    delegate bool EnumWindowsProc(IntPtr hwnd, IntPtr lParam);

    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr CreateDesktop(string name, IntPtr device, IntPtr mode, uint flags, uint access, IntPtr security);
    [DllImport("user32.dll")] static extern bool CloseDesktop(IntPtr desktop);
    [DllImport("user32.dll")] static extern bool EnumDesktopWindows(IntPtr desktop, EnumWindowsProc callback, IntPtr lParam);
    [DllImport("user32.dll")] static extern bool EnumWindows(EnumWindowsProc callback, IntPtr lParam);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr hwnd, StringBuilder text, int max);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr hwnd, StringBuilder text, int max);
    [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr parent, EnumWindowsProc callback, IntPtr lParam);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessageTimeout(IntPtr hwnd, uint msg, IntPtr wParam, StringBuilder lParam, uint flags, uint timeout, out IntPtr result);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr CreateJobObject(IntPtr security, string name);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool SetInformationJobObject(IntPtr job, int infoClass, ref ExtendedLimits limits, uint size);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool QueryInformationJobObject(IntPtr job, int infoClass, IntPtr info, uint size, out uint returned);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool QueryInformationJobObject(IntPtr job, int infoClass, out ExtendedLimits info, uint size, out uint returned);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateProcess(string app, StringBuilder command, IntPtr processSecurity, IntPtr threadSecurity,
        bool inheritHandles, uint flags, IntPtr environment, string directory, ref Startup startup, out ProcessInfo process);
    [DllImport("kernel32.dll", SetLastError = true)] static extern uint ResumeThread(IntPtr thread);
    [DllImport("kernel32.dll", SetLastError = true)] static extern uint WaitForSingleObject(IntPtr handle, uint timeout);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetExitCodeProcess(IntPtr process, out uint code);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool TerminateProcess(IntPtr process, uint code);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool TerminateJobObject(IntPtr job, uint code);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr CreateToolhelp32Snapshot(uint flags, uint pid);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool Process32FirstW(IntPtr snapshot, ref ProcessEntry32 entry);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern bool Process32NextW(IntPtr snapshot, ref ProcessEntry32 entry);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GlobalMemoryStatusEx(ref MemoryStatusEx status);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool K32GetProcessMemoryInfo(IntPtr process, out ProcessMemoryCounters counters, uint size);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint access, bool inheritHandle, uint pid);
    [DllImport("user32.dll", SetLastError = true)] static extern IntPtr GetProcessWindowStation();
    [DllImport("user32.dll", SetLastError = true)] static extern IntPtr GetThreadDesktop(uint threadId);
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool GetUserObjectInformation(IntPtr handle, int index, StringBuilder info, int length, out int needed);

    const uint CreateSuspended = 0x4, CreateUnicodeEnvironment = 0x400, BelowNormalPriority = 0x4000, CreateNoWindow = 0x08000000;
    const uint KillOnJobClose = 0x2000, DieOnUnhandledException = 0x400, JobMemoryLimit = 0x200;
    const int ExtendedLimitInformation = 9, BasicProcessIdList = 3;
    const uint QueryLimitedInformation = 0x1000;
    /// <summary>The exit code of every process the watchdog ended (TerminateJobObject).</summary>
    public const uint WatchdogExitCode = 123;
    const double GiB = 1024.0 * 1024.0 * 1024.0;

    IntPtr _desktop, _job;
    ProcessInfo _process;
    public string DesktopName { get; private set; }
    public int Pid { get { return (int)_process.pid; } }
    public ulong JobMemoryLimitBytes { get; private set; }

    // Native memory watchdog. Everything it touches is guarded by _watchLock, which Dispose also takes before it closes
    // the job handle: the timer can only ever terminate THIS run's job (never a closed handle whose value Windows has
    // handed to another object), never a process by id.
    readonly object _watchLock = new object();
    System.Threading.Timer _watchdog;
    bool _watchStopped;
    ulong _physicalFloor, _commitFloor;
    string _watchdogReason;

    /// <summary>Why the native watchdog ended the job ("available RAM 3.9 GB under 4 GB, native watchdog at
    /// 2026-10-13T01:02:03.456Z" or "commit headroom ..."), or null when it did not.</summary>
    public string WatchdogReason { get { lock (_watchLock) return _watchdogReason; } }

    /// <summary>Starts <paramref name="app"/> on a private desktop in a kill-on-close job.</summary>
    /// <param name="environment">Variables to set or override for the child (null: inherit unchanged).</param>
    /// <param name="jobMemoryLimitBytes">Committed-memory cap for the whole job (0: no cap).</param>
    /// <param name="physicalKillFloorBytes">The watchdog ends the job when available physical RAM falls under this (0: off).</param>
    /// <param name="commitKillFloorBytes">The watchdog ends the job when the commit headroom falls under this (0: off).</param>
    public static HiddenDesktopProcess Start(string app, string arguments, string directory, IDictionary environment, ulong jobMemoryLimitBytes,
        ulong physicalKillFloorBytes, ulong commitKillFloorBytes)
    {
        var p = new HiddenDesktopProcess();
        try { p.Launch(app, arguments, directory, environment, jobMemoryLimitBytes, physicalKillFloorBytes, commitKillFloorBytes); }
        catch { p.Dispose(); throw; }
        return p;
    }

    void Launch(string app, string arguments, string directory, IDictionary environment, ulong jobMemoryLimitBytes,
        ulong physicalKillFloorBytes, ulong commitKillFloorBytes)
    {
        // The graphics guard independently checks the current thread's desktop against this exact
        // child-only identity. Creating a desktop never switches the user's input desktop.
        IDictionary childEnvironment = environment == null ? null : new Hashtable(environment);
        bool graphics = childEnvironment != null && string.Equals(Convert.ToString(childEnvironment["BYZ_SELFTEST_GRAPHICS"]), "1", StringComparison.Ordinal);
        string runId = graphics ? Convert.ToString(childEnvironment["BYZ_SELFTEST_RUN"]) : null;
        if (graphics && !System.Text.RegularExpressions.Regex.IsMatch(runId ?? "", "\\A[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\\z"))
            throw new ArgumentException("A graphics startup desktop requires a valid BYZ_SELFTEST_RUN.");
        DesktopName = "ByzSelfTest-" + (graphics ? runId + "-" : "") + Guid.NewGuid().ToString("N");
        if (graphics) childEnvironment["BYZ_SELFTEST_DESKTOP"] = DesktopName;
        _desktop = CreateDesktop(DesktopName, IntPtr.Zero, IntPtr.Zero, 0, 0xF01FF, IntPtr.Zero);
        if (_desktop == IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error(), "CreateDesktop");
        _job = CreateJobObject(IntPtr.Zero, null);
        if (_job == IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error(), "CreateJobObject");
        var limits = new ExtendedLimits();
        limits.basic.flags = KillOnJobClose | DieOnUnhandledException;
        if (jobMemoryLimitBytes > 0)
        {
            limits.basic.flags |= JobMemoryLimit;
            limits.jobMemory = new UIntPtr(jobMemoryLimitBytes);
            JobMemoryLimitBytes = jobMemoryLimitBytes;
        }
        if (!SetInformationJobObject(_job, ExtendedLimitInformation, ref limits, (uint)Marshal.SizeOf(typeof(ExtendedLimits))))
            throw new Win32Exception(Marshal.GetLastWin32Error(), "SetInformationJobObject");
        // The watchdog runs from here on (an empty job is left alone), so it guards the game from its first instruction.
        StartWatchdog(physicalKillFloorBytes, commitKillFloorBytes);

        IntPtr block = IntPtr.Zero;
        uint flags = CreateSuspended | BelowNormalPriority | CreateNoWindow;
        if (childEnvironment != null)
        {
            block = EnvironmentBlock(childEnvironment);
            flags |= CreateUnicodeEnvironment;
        }
        try
        {
            // Graphics needs an ordinary window on its isolated desktop; never activate it or switch desktops.
            // Batch keeps SW_HIDE. SW_SHOWNOACTIVATE is confined by the explicit private lpDesktop above.
            var startup = new Startup { cb = Marshal.SizeOf(typeof(Startup)), desktop = "WinSta0\\" + DesktopName, flags = 1, show = (short)(graphics ? 4 : 0) };
            if (!CreateProcess(app, new StringBuilder("\"" + app + "\" " + arguments), IntPtr.Zero, IntPtr.Zero, false,
                    flags, block, directory, ref startup, out _process))
                throw new Win32Exception(Marshal.GetLastWin32Error(), "CreateProcess");
        }
        finally
        {
            if (block != IntPtr.Zero) Marshal.FreeHGlobal(block);
        }
        if (!AssignProcessToJobObject(_job, _process.process))
        {
            TerminateProcess(_process.process, 125);
            throw new Win32Exception(Marshal.GetLastWin32Error(), "AssignProcessToJobObject");
        }
        // A failed read may have cancelled the still-empty Job before creation.
        // Never resume a subsequently assigned game under a latched watchdog.
        // Start()'s existing failure cleanup closes the owned kill-on-close Job.
        if (WatchdogReason != null)
            throw new InvalidOperationException("Memory watchdog refused before resume: " + WatchdogReason);
        if (ResumeThread(_process.thread) == uint.MaxValue)
        {
            int error = Marshal.GetLastWin32Error();
            if (WatchdogReason == null) throw new Win32Exception(error, "ResumeThread");
            // The watchdog ended the job before the resume: the runner sees the exit and reads WatchdogReason.
        }
    }

    void StartWatchdog(ulong physicalFloorBytes, ulong commitFloorBytes)
    {
        lock (_watchLock)
        {
            _physicalFloor = physicalFloorBytes;
            _commitFloor = commitFloorBytes;
            if (_watchStopped || (physicalFloorBytes == 0 && commitFloorBytes == 0)) return;
            _watchdog = new System.Threading.Timer(Watch, null, 0, 100);
        }
    }

    // Pure production boundary shared by the timer and its regression fixture.
    // Available zero is valid exhaustion and is handled by the configured floor.
    internal static string MemoryTelemetryFault(bool success, ulong totalPhysical, ulong availablePhysical,
        ulong totalCommit, ulong availableCommit, double querySeconds)
    {
        if (!success) return "GlobalMemoryStatusEx failed";
        if (totalPhysical == 0 || totalCommit == 0 || availablePhysical > totalPhysical || availableCommit > totalCommit)
            return "incoherent memory telemetry";
        if (double.IsNaN(querySeconds) || double.IsInfinity(querySeconds) || querySeconds < 0 || querySeconds > 0.5)
            return "slow or invalid memory telemetry clock";
        return null;
    }

    // Called only under _watchLock, preserving ownership across termination and
    // Dispose. Record an attempted cancellation and its result, never success by
    // inference. An independently guarded caller must still prove process exit.
    void AbortWatchdogJob(string reason)
    {
        if (_watchStopped || _job == IntPtr.Zero || _watchdogReason != null) return;
        bool terminated = false;
        string outcome;
        try
        {
            terminated = TerminateJobObject(_job, WatchdogExitCode);
            outcome = terminated ? "TerminateJobObject succeeded" :
                "TerminateJobObject FAILED Win32=" + Marshal.GetLastWin32Error().ToString(CultureInfo.InvariantCulture);
        }
        catch (Exception ex) { outcome = "TerminateJobObject threw " + ex.GetType().Name; }
        _watchdogReason = reason + "; " + outcome + ", native watchdog at " + DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture);
    }

    /// <summary>One 100 ms watchdog pass. Invalid/failed/slow telemetry requests
    /// termination of this retained owned Job; no process is terminated by PID.
    /// A blocked timer/native call still requires an independent outer guardian.</summary>
    void Watch(object state)
    {
        lock (_watchLock)
        {
            if (_watchStopped || _job == IntPtr.Zero || _watchdogReason != null) return;
            try
            {
                var s = new MemoryStatusEx { length = (uint)Marshal.SizeOf(typeof(MemoryStatusEx)) };
                long began = Stopwatch.GetTimestamp();
                bool success = GlobalMemoryStatusEx(ref s);
                double querySeconds = (Stopwatch.GetTimestamp() - began) / (double)Stopwatch.Frequency;
                string fault = MemoryTelemetryFault(success, s.totalPhys, s.availPhys, s.totalPageFile, s.availPageFile, querySeconds);
                if (fault != null) { AbortWatchdogJob(fault); return; }
                if (_physicalFloor > 0 && s.availPhys < _physicalFloor)
                    AbortWatchdogJob(string.Format(CultureInfo.InvariantCulture, "available RAM {0:0.0} GB under {1:0.##} GB", s.availPhys / GiB, _physicalFloor / GiB));
                else if (_commitFloor > 0 && s.availPageFile < _commitFloor)
                    AbortWatchdogJob(string.Format(CultureInfo.InvariantCulture, "commit headroom {0:0.0} GB under {1:0.##} GB", s.availPageFile / GiB, _commitFloor / GiB));
            }
            catch (Exception ex) { AbortWatchdogJob("memory watchdog fault " + ex.GetType().Name); }
        }
    }

    /// <summary>The runner's environment with <paramref name="overrides"/> applied, as a sorted Unicode block.</summary>
    static IntPtr EnvironmentBlock(IDictionary overrides)
    {
        var vars = new SortedDictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (DictionaryEntry e in Environment.GetEnvironmentVariables()) vars[(string)e.Key] = (string)e.Value;
        foreach (DictionaryEntry e in overrides)
        {
            if (e.Value == null) vars.Remove((string)e.Key);
            else vars[(string)e.Key] = e.Value.ToString();
        }
        var sb = new StringBuilder();
        foreach (var kv in vars) sb.Append(kv.Key).Append('=').Append(kv.Value).Append('\0');
        sb.Append('\0');
        return Marshal.StringToHGlobalUni(sb.ToString());
    }

    /// <summary>True when the game process has exited (waits up to <paramref name="milliseconds"/>).</summary>
    public bool WaitForExit(uint milliseconds) { return WaitForSingleObject(_process.process, milliseconds) == 0; }

    public uint ExitCode
    {
        get { uint code; return GetExitCodeProcess(_process.process, out code) ? code : uint.MaxValue; }
    }

    /// <summary>Process ids currently in the job (the game and any child it started).</summary>
    public int[] JobPids()
    {
        const int max = 256;
        int size = 8 + IntPtr.Size * max;
        IntPtr buffer = Marshal.AllocHGlobal(size);
        try
        {
            uint returned;
            if (_job == IntPtr.Zero || !QueryInformationJobObject(_job, BasicProcessIdList, buffer, (uint)size, out returned)) return new int[0];
            int count = Marshal.ReadInt32(buffer, 4);
            var pids = new int[Math.Min(count, max)];
            for (int i = 0; i < pids.Length; i++) pids[i] = (int)Marshal.ReadIntPtr(buffer, 8 + i * IntPtr.Size).ToInt64();
            return pids;
        }
        finally { Marshal.FreeHGlobal(buffer); }
    }

    /// <summary>The game and every process descending from it (Toolhelp snapshot), including any that left the job.</summary>
    public int[] DescendantPids()
    {
        var result = new HashSet<int> { Pid };
        var parents = new List<KeyValuePair<int, int>>();
        IntPtr snap = CreateToolhelp32Snapshot(0x2, 0);   // TH32CS_SNAPPROCESS
        if (snap == IntPtr.Zero || snap == new IntPtr(-1)) return new[] { Pid };
        try
        {
            var e = new ProcessEntry32 { size = (uint)Marshal.SizeOf(typeof(ProcessEntry32)) };
            if (Process32FirstW(snap, ref e))
                do { parents.Add(new KeyValuePair<int, int>((int)e.pid, (int)e.parentPid)); } while (Process32NextW(snap, ref e));
        }
        finally { CloseHandle(snap); }
        bool added = true;
        while (added)
        {
            added = false;
            foreach (var kv in parents)
                if (!result.Contains(kv.Key) && result.Contains(kv.Value) && kv.Key != 0) { result.Add(kv.Key); added = true; }
        }
        var arr = new int[result.Count];
        result.CopyTo(arr);
        return arr;
    }

    /// <summary>Every process id the run owns: the job's list and the game's descendants.</summary>
    public HashSet<uint> OwnedPids()
    {
        var pids = new HashSet<uint>();
        foreach (int pid in JobPids()) pids.Add((uint)pid);
        foreach (int pid in DescendantPids()) pids.Add((uint)pid);
        return pids;
    }

    /// <summary>Visible top-level windows of the run's processes on the desktop this thread uses (the user's).</summary>
    public string[] WindowsOnUserDesktop()
    {
        var pids = OwnedPids();
        var found = new List<string>();
        EnumWindows((hwnd, l) =>
        {
            uint pid;
            GetWindowThreadProcessId(hwnd, out pid);
            if (pids.Contains(pid) && IsWindowVisible(hwnd)) found.Add(Describe(hwnd, pid));
            return true;
        }, IntPtr.Zero);
        return found.ToArray();
    }

    /// <summary>Top-level windows on the private desktop (visible flag included): what the game created there.</summary>
    public string[] WindowsOnPrivateDesktop()
    {
        var found = new List<string>();
        if (_desktop == IntPtr.Zero) return found.ToArray();
        EnumDesktopWindows(_desktop, (hwnd, l) =>
        {
            uint pid;
            GetWindowThreadProcessId(hwnd, out pid);
            found.Add(Describe(hwnd, pid) + (IsWindowVisible(hwnd) ? " visible" : " hidden"));
            return true;
        }, IntPtr.Zero);
        return found.ToArray();
    }

    /// <summary>Visible standard dialogs (class #32770, a MessageBox or similar) of the run's processes on the private
    /// desktop, as "0x&lt;hwnd&gt;|pid &lt;pid&gt;|&lt;title&gt;". A modal one blocks the game until someone presses a button nobody can see.</summary>
    public string[] VisibleDialogsOfRun()
    {
        var found = new List<string>();
        if (_desktop == IntPtr.Zero) return found.ToArray();
        var pids = OwnedPids();
        EnumDesktopWindows(_desktop, (hwnd, l) =>
        {
            uint pid;
            GetWindowThreadProcessId(hwnd, out pid);
            if (!pids.Contains(pid) || !IsWindowVisible(hwnd)) return true;
            var cls = new StringBuilder(64);
            GetClassName(hwnd, cls, 64);
            if (cls.ToString() != "#32770") return true;
            var title = new StringBuilder(256);
            GetWindowText(hwnd, title, 256);
            found.Add("0x" + hwnd.ToInt64().ToString("x") + "|pid " + pid + "|" + title);
            return true;
        }, IntPtr.Zero);
        return found.ToArray();
    }

    /// <summary>The text of a dialog's Static child controls (WM_GETTEXT with a 500 ms timeout, so a hung owner
    /// cannot stall the runner), joined by " / ". Empty when there is none or the window is gone.</summary>
    public static string DialogText(long hwnd)
    {
        var parts = new List<string>();
        EnumChildWindows(new IntPtr(hwnd), (child, l) =>
        {
            var cls = new StringBuilder(64);
            GetClassName(child, cls, 64);
            if (cls.ToString() != "Static" || parts.Count >= 16) return true;
            var text = new StringBuilder(4096);
            IntPtr ignored;
            const uint WM_GETTEXT = 0x000D, SMTO_ABORTIFHUNG = 0x0002;
            if (SendMessageTimeout(child, WM_GETTEXT, new IntPtr(text.Capacity), text, SMTO_ABORTIFHUNG, 500, out ignored) != IntPtr.Zero)
            {
                string s = text.ToString().Trim();
                if (s.Length > 0) parts.Add(s.Replace("\r", " ").Replace("\n", " "));
            }
            return true;
        }, IntPtr.Zero);
        return string.Join(" / ", parts);
    }

    static string Describe(IntPtr hwnd, uint pid)
    {
        var title = new StringBuilder(256);
        var cls = new StringBuilder(256);
        GetWindowText(hwnd, title, 256);
        GetClassName(hwnd, cls, 256);
        return "pid " + pid + " class '" + cls + "' title '" + title + "'";
    }

    /// <summary>Peak committed memory of the whole job so far, in bytes (0 when unknown).</summary>
    public ulong PeakJobMemoryBytes()
    {
        ExtendedLimits info;
        uint returned;
        if (_job == IntPtr.Zero || !QueryInformationJobObject(_job, ExtendedLimitInformation, out info, (uint)Marshal.SizeOf(typeof(ExtendedLimits)), out returned)) return 0;
        return info.peakJobMemory.ToUInt64();
    }

    /// <summary>Peak working set (physical memory) of the game process so far, in bytes (0 when unknown).</summary>
    public ulong PeakWorkingSetBytes()
    {
        if (_process.process == IntPtr.Zero) return 0;
        ProcessMemoryCounters c;
        return K32GetProcessMemoryInfo(_process.process, out c, (uint)Marshal.SizeOf(typeof(ProcessMemoryCounters))) ? c.peakWorkingSetSize.ToUInt64() : 0;
    }

    /// <summary>Current working set (physical memory) summed over the run's processes (OwnedPids(): the game, its
    /// Chromium child and any descendant), in bytes. Each process is opened for query only.</summary>
    public ulong JobWorkingSetBytes() { return JobWorkingSetBytes(OwnedPids()); }

    /// <summary>As JobWorkingSetBytes(), over <paramref name="owned"/> (an OwnedPids() set the caller already has).</summary>
    public ulong JobWorkingSetBytes(HashSet<uint> owned)
    {
        ulong sum = 0;
        foreach (uint pid in owned ?? OwnedPids())
        {
            IntPtr h = OpenProcess(QueryLimitedInformation, false, pid);
            if (h == IntPtr.Zero) continue;   // gone already
            try
            {
                ProcessMemoryCounters c;
                if (K32GetProcessMemoryInfo(h, out c, (uint)Marshal.SizeOf(typeof(ProcessMemoryCounters)))) sum += c.workingSetSize.ToUInt64();
            }
            finally { CloseHandle(h); }
        }
        return sum;
    }

    /// <summary>Commit headroom of the system (GlobalMemoryStatusEx ullAvailPageFile: what can still be committed), in bytes.</summary>
    public static ulong AvailableCommitBytes()
    {
        var s = new MemoryStatusEx { length = (uint)Marshal.SizeOf(typeof(MemoryStatusEx)) };
        return GlobalMemoryStatusEx(ref s) ? s.availPageFile : 0;
    }

    /// <summary>The system commit limit (GlobalMemoryStatusEx ullTotalPageFile: RAM plus page files), in bytes.</summary>
    public static ulong CommitLimitBytes()
    {
        var s = new MemoryStatusEx { length = (uint)Marshal.SizeOf(typeof(MemoryStatusEx)) };
        return GlobalMemoryStatusEx(ref s) ? s.totalPageFile : 0;
    }

    /// <summary>Available physical memory of the machine, in bytes.</summary>
    public static ulong AvailablePhysicalBytes()
    {
        var s = new MemoryStatusEx { length = (uint)Marshal.SizeOf(typeof(MemoryStatusEx)) };
        return GlobalMemoryStatusEx(ref s) ? s.availPhys : 0;
    }

    /// <summary>"&lt;window station&gt;\&lt;desktop&gt;" of the calling thread (the user's is WinSta0\Default).</summary>
    public static string CurrentStationAndDesktop()
    {
        return ObjectName(GetProcessWindowStation()) + "\\" + ObjectName(GetThreadDesktop(GetCurrentThreadId()));
    }

    static string ObjectName(IntPtr handle)
    {
        if (handle == IntPtr.Zero) return "?";
        var name = new StringBuilder(256);
        int needed;
        return GetUserObjectInformation(handle, 2, name, name.Capacity * 2, out needed) ? name.ToString() : "?";   // UOI_NAME
    }

    /// <summary>Total physical memory of the machine, in bytes.</summary>
    public static ulong TotalPhysicalBytes()
    {
        var s = new MemoryStatusEx { length = (uint)Marshal.SizeOf(typeof(MemoryStatusEx)) };
        return GlobalMemoryStatusEx(ref s) ? s.totalPhys : 0;
    }

    /// <summary>Ends the game and every child (the job), for a timeout or a window on the user's desktop.</summary>
    public void Kill()
    {
        if (_job != IntPtr.Zero) TerminateJobObject(_job, 124);
        if (_process.process != IntPtr.Zero) WaitForSingleObject(_process.process, 10000);
    }

    public void Dispose()
    {
        // The watchdog stops before the job handle closes (same lock: no pass can run between the two). Closing the job
        // ends anything still running in it (KILL_ON_JOB_CLOSE).
        lock (_watchLock)
        {
            _watchStopped = true;
            if (_watchdog != null) { _watchdog.Dispose(); _watchdog = null; }
            if (_job != IntPtr.Zero) { CloseHandle(_job); _job = IntPtr.Zero; }
        }
        if (_process.thread != IntPtr.Zero) { CloseHandle(_process.thread); _process.thread = IntPtr.Zero; }
        if (_process.process != IntPtr.Zero) { CloseHandle(_process.process); _process.process = IntPtr.Zero; }
        if (_desktop != IntPtr.Zero) { CloseDesktop(_desktop); _desktop = IntPtr.Zero; }
    }
}
