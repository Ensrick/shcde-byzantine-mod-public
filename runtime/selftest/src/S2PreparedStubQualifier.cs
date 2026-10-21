// PRIVATE SOURCE ONLY. Pinned RedBird1.5 Windows/All/AfterCallback, one S2 aperture.
// No hook construction, generation, enabling, replacement callback or private access here.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using Iced.Intel;
using Microsoft.Extensions.Logging;
using RedBird.Abstractions.Hooks;
using RedBird.X64.Hooks;

namespace ByzantineSelfTest
{
    // Raw bytes remain available on an encoding/join failure; this has no resolved targets.
    internal class S2PreparedStubReadback
    {
        internal readonly ulong StubAddress;
        internal readonly byte[] CodeBytes;
        internal readonly string CodeSHA256;
        internal int CodeLength { get { return CodeBytes.Length; } }
        internal S2PreparedStubReadback(ulong stub, byte[] bytes)
        {
            StubAddress = stub; CodeBytes = bytes;
            using (var sha = SHA256.Create()) CodeSHA256 = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
        }
    }
    internal sealed class S2PreparedStubReadout : S2PreparedStubReadback
    {
        internal readonly ulong CallbackAddress, TakenTarget, NormalTarget;
        // False for pure encoding fixtures; true only after actual prepare's VirtualQuery.
        internal readonly bool CallbackExecutableMappingObserved;
        // Conservative NEW shared code-slab charge, even when this allocation reused a slab.
        internal const int NativeCodeReservationChargeBytes = 65536;
        // Pointer is observable; identity of the guarded delegate is SOURCE-backed only.
        internal const bool CallbackIdentityIndependentlyProven = false;
        internal const string RuntimeThunkJitNativeBytes = "UNKNOWN; existing overall Job applies";
        internal S2PreparedStubReadout(ulong stub, ulong callback, ulong image, byte[] bytes,
            bool callbackExecutableMappingObserved = false) : base(stub, bytes)
        {
            CallbackAddress = callback; TakenTarget = image + 0x184992; NormalTarget = image + 0x184238;
            CallbackExecutableMappingObserved = callbackExecutableMappingObserved;
        }
    }

    internal sealed class S2PreparedStubQualifier : ILoggerFactory
    {
        internal const int MaxCodeBytes = 65536;
        private const ulong MaxUserAddress = 0x00007fffffffffffUL;
        private readonly string _name;
        private readonly ulong _image, _target;
        private readonly object _sync = new object();
        private readonly CaptureLogger _logger;
        private readonly QuietLogger _quiet = new QuietLogger();
        private int _events, _attempted;
        private bool _eventFault;
        private ulong _address;
        private int _length;
        internal S2PreparedStubReadback RawReadback { get; private set; }

        internal S2PreparedStubQualifier(string exactHookName, ulong imageBase)
        {
            if (string.IsNullOrEmpty(exactHookName) || exactHookName.Length > 96 || imageBase == 0 || imageBase > MaxUserAddress - 0x184992)
                throw new ArgumentException("S2 prepared qualifier identity");
            _name = exactHookName; _image = imageBase; _target = imageBase + 0x184229;
            _logger = new CaptureLogger(this);
        }

        public ILogger CreateLogger(string categoryName) { return categoryName == "X64InlineHook" ? (ILogger)_logger : _quiet; }
        public void AddProvider(ILoggerProvider provider) { throw new NotSupportedException("Owned fixed capture only"); }
        // Owner retains this factory with the hook. This does not dispose any native owner.
        public void Dispose() { }

        private void Capture<TState>(LogLevel level, EventId id, TState state, Exception exception)
        {
            if (id.Id != 25) return;
            lock (_sync)
            {
                if (_events < 2) _events++;
                if (_events != 1) { _eventFault = true; return; }
                try
                {
                    if (level != LogLevel.Information || id.Name != "InlineHookStubCompiled" || exception != null)
                        throw new InvalidOperationException();
                    var fields = state as IEnumerable<KeyValuePair<string, object>>;
                    if (fields == null) throw new InvalidOperationException();
                    int seen = 0, count = 0; ulong address = 0; int length = 0;
                    foreach (var field in fields)
                    {
                        if (++count > 5) throw new InvalidOperationException();
                        int bit;
                        switch (field.Key)
                        {
                            case "Name": bit = 1; if (!(field.Value is string) || (string)field.Value != _name) throw new InvalidOperationException(); break;
                            case "AllocatedStubAddress": bit = 2; if (!(field.Value is ulong)) throw new InvalidOperationException(); address = (ulong)field.Value; break;
                            case "StubCodeLength": bit = 4; if (!(field.Value is int)) throw new InvalidOperationException(); length = (int)field.Value; break;
                            case "TargetAddress": bit = 8; if (!(field.Value is ulong) || (ulong)field.Value != _target) throw new InvalidOperationException(); break;
                            case "{OriginalFormat}": bit = 16; if (!(field.Value is string) || (string)field.Value != "[{Name}] compiled stub at 0x{AllocatedStubAddress:X16}, size: {StubCodeLength} bytes (target: 0x{TargetAddress:X16}).") throw new InvalidOperationException(); break;
                            default: throw new InvalidOperationException();
                        }
                        if ((seen & bit) != 0) throw new InvalidOperationException();
                        seen |= bit;
                    }
                    if (seen != 31 || !ValidRange(address, length)) throw new InvalidOperationException();
                    _address = address; _length = length;
                }
                catch { _eventFault = true; }
            }
        }

        // Value-only join is shared with focused tests; tests do not construct a hook.
        internal bool TryJoinPrepared(HookState state, bool installed, ulong target, ulong address, int displaced,
            out int length, out string why)
        {
            lock (_sync)
            {
                length = 0;
                if (_eventFault || _events != 1) { why = "compile-event"; return false; }
                if (state != HookState.Prepared || installed || target != _target || address != _address || displaced != 15)
                { why = "prepared-identity"; return false; }
                length = _length; why = null; return true;
            }
        }

        // Called once by the strongly rooted owner, under engine L, AFTER Commit(false)/Require,
        // BEFORE any Enable/Dispose. Public properties are joined again after the bounded read.
        internal bool TryQualifyPrepared(X64InlineHook hook, out S2PreparedStubReadout readout, out string why)
        {
            readout = null; why = "qualification-attempted";
            if (Interlocked.Exchange(ref _attempted, 1) != 0) return false;
            if (hook == null) { why = "prepared-missing"; return false; }
            try
            {
                ulong address = unchecked((ulong)hook.StubAddress.ToInt64()); int length;
                if (!TryJoinPrepared(hook.State, hook.IsInstalled, hook.TargetAddress, address, hook.DisplacedByteCount, out length, out why)) return false;
                if (IntPtr.Size != 8 || Environment.OSVersion.Platform != PlatformID.Win32NT)
                { why = "windows-x64-only"; return false; }
                if (!ReadableOwnedStub(address, length)) { why = "stub-memory"; return false; }
                var bytes = new byte[length]; Marshal.Copy(new IntPtr(unchecked((long)address)), bytes, 0, length);
                // Preserve this exact first read before any subsequent identity/encoding check.
                RawReadback = new S2PreparedStubReadback(address, bytes);
                int sameLength;
                if (!TryJoinPrepared(hook.State, hook.IsInstalled, hook.TargetAddress, unchecked((ulong)hook.StubAddress.ToInt64()), hook.DisplacedByteCount, out sameLength, out why) || sameLength != length)
                { why = "prepared-changed"; return false; }
                S2PreparedStubReadout encoding;
                if (!TryValidateEncoding(bytes, address, _image, out encoding, out why)) return false;
                if (!ExecutableCallback(encoding.CallbackAddress)) { why = "callback-memory"; return false; }
                readout = new S2PreparedStubReadout(address, encoding.CallbackAddress, _image, bytes, true);
                return true;
            }
            catch { why = "qualification-fault"; return false; }
        }

        private static bool ValidRange(ulong address, int length)
        { return address != 0 && length > 0 && length <= MaxCodeBytes && address <= MaxUserAddress - (ulong)length; }

        [StructLayout(LayoutKind.Sequential)]
        private struct MemoryInfo
        {
            internal IntPtr BaseAddress, AllocationBase;
            internal uint AllocationProtect;
            internal UIntPtr RegionSize;
            internal uint State, Protect, Type;
        }
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern UIntPtr VirtualQuery(IntPtr address, out MemoryInfo info, UIntPtr length);

        private static bool ReadableOwnedStub(ulong address, int length)
        {
            if (!ValidRange(address, length)) return false;
            int size = Marshal.SizeOf(typeof(MemoryInfo));
            if (size != 48) return false;
            ulong end = address + (ulong)length, cursor = address, allocation = 0;
            // At most17 nonempty page regions across a <=64KiB range on this Windows build.
            for (int count = 0; count < 17 && cursor < end; count++)
            {
                MemoryInfo info;
                if (VirtualQuery(new IntPtr(unchecked((long)cursor)), out info, (UIntPtr)(uint)size).ToUInt64() != (ulong)size) return false;
                ulong start = unchecked((ulong)info.BaseAddress.ToInt64()), region = info.RegionSize.ToUInt64();
                ulong currentAllocation = unchecked((ulong)info.AllocationBase.ToInt64());
                if (count == 0) allocation = currentAllocation;
                if (allocation == 0 || currentAllocation != allocation || allocation > address || end - allocation > 65536 ||
                    start > cursor || region == 0 || region > MaxUserAddress || start > MaxUserAddress - region || start + region <= cursor ||
                    info.State != 0x1000 || info.Type != 0x20000 || (info.Protect != 0x20 && info.Protect != 0x40)) return false;
                cursor = Math.Min(end, start + region);
            }
            return cursor == end;
        }

        // Mapping check only: do not read callback code or claim its guarded-delegate identity.
        // The owner/hook roots are still required to keep the source-constructed thunk alive.
        private static bool ExecutableCallback(ulong address)
        {
            if (!ValidRange(address, 1)) return false;
            int size = Marshal.SizeOf(typeof(MemoryInfo)); if (size != 48) return false;
            MemoryInfo info;
            if (VirtualQuery(new IntPtr(unchecked((long)address)), out info, (UIntPtr)(uint)size).ToUInt64() != (ulong)size) return false;
            ulong start = unchecked((ulong)info.BaseAddress.ToInt64()), length = info.RegionSize.ToUInt64();
            uint permission = info.Protect & 0xff;
            return start <= address && length > 0 && length <= MaxUserAddress && start <= MaxUserAddress - length && start + length > address &&
                info.State == 0x1000 && (info.Type == 0x20000 || info.Type == 0x1000000) && (info.Protect & 0x100) == 0 &&
                (permission == 0x10 || permission == 0x20 || permission == 0x40 || permission == 0x80);
        }

        // Real Iced decoder; fixed Windows/All generator grammar, not an x86 emulator.
        // This is also the actual method used by synthetic managed corruption fixtures.
        internal static bool TryValidateEncoding(byte[] bytes, ulong stub, ulong image,
            out S2PreparedStubReadout readout, out string why)
        {
            readout = null; why = "encoding";
            if (bytes == null || !ValidRange(stub, bytes.Length) || image == 0 || image > MaxUserAddress - 0x184992) return false;
            try
            {
                var cursor = new Shape(bytes, stub);
                cursor.Immediate(Mnemonic.Sub, Register.RSP, 144);
                Register[] low = { Register.RAX, Register.RBX, Register.RCX, Register.RDX, Register.RSI, Register.RDI, Register.RBP };
                for (int i = 0; i < low.Length; i++) cursor.Store(low[i], i * 8);
                cursor.Lea(Register.RAX, 144); cursor.Store(Register.RAX, 56);
                Register[] high = { Register.R8, Register.R9, Register.R10, Register.R11, Register.R12, Register.R13, Register.R14, Register.R15 };
                for (int i = 0; i < high.Length; i++) cursor.Store(high[i], 64 + i * 8);
                cursor.None(Mnemonic.Pushfq); cursor.One(Mnemonic.Pop, Register.RAX);
                cursor.Store(Register.RAX, 128); cursor.Load(Register.RAX, 0);
                cursor.Registers(Mnemonic.Mov, Register.RAX, Register.RSP);
                cursor.Registers(Mnemonic.Mov, Register.RCX, Register.RAX);
                cursor.Immediate(Mnemonic.And, Register.RSP, -16);
                cursor.Immediate(Mnemonic.Sub, Register.RSP, 16); cursor.Store(Register.RAX, 0);
                cursor.Immediate(Mnemonic.Sub, Register.RSP, 32);
                var callback = cursor.Next();
                cursor.Require(callback.Code == Code.Mov_r64_imm64 && callback.OpCount == 2 && callback.Op0Register == Register.RAX && callback.Op1Kind == OpKind.Immediate64 && callback.Immediate64 != 0 && callback.Immediate64 <= MaxUserAddress);
                cursor.One(Mnemonic.Call, Register.RAX);
                cursor.Immediate(Mnemonic.Add, Register.RSP, 32); cursor.Load(Register.RSP, 0);
                cursor.Load(Register.RAX, 128); cursor.One(Mnemonic.Push, Register.RAX); cursor.None(Mnemonic.Popfq);
                for (int i = high.Length - 1; i >= 0; i--) cursor.Load(high[i], 64 + i * 8);
                for (int i = low.Length - 1; i >= 0; i--) cursor.Load(low[i], i * 8);
                cursor.Immediate(Mnemonic.Add, Register.RSP, 144);
                var replay = cursor.Next();
                cursor.Require(replay.Code == Code.Mov_r32_rm32 && replay.OpCount == 2 && replay.Op0Register == Register.ECX &&
                    replay.Op1Kind == OpKind.Memory && replay.MemoryBase == Register.R8 && replay.MemoryIndex == Register.None && replay.MemoryDisplacement64 == 0x9ac);
                cursor.Registers(Mnemonic.Cmp, Register.EDX, Register.EAX);
                var branch = cursor.Next();
                cursor.Require(branch.Mnemonic == Mnemonic.Jle && branch.OpCount == 1 && branch.Op0Kind == OpKind.NearBranch64 && branch.NearBranchTarget == image + 0x184992);
                var tail = cursor.Next();
                cursor.Require(tail.Code == Code.Jmp_rm64 && tail.Length == 6 && tail.Op0Kind == OpKind.Memory && tail.MemoryBase == Register.RIP && tail.IPRelativeMemoryAddress == tail.NextIP);
                int data = checked((int)(tail.NextIP - stub));
                cursor.Require(data >= 0 && data + 8 == bytes.Length && BitConverter.ToUInt64(bytes, data) == image + 0x184238);
                // No linear decoding of the final8-byte JMP pointer as instructions.
                readout = new S2PreparedStubReadout(stub, callback.Immediate64, image, bytes); why = null; return true;
            }
            catch { return false; }
        }

        private sealed class Shape
        {
            private readonly Decoder _decoder;
            private readonly ulong _end;
            private int _count;
            internal Shape(byte[] bytes, ulong start) { _decoder = Decoder.Create(64, bytes, start, DecoderOptions.None); _end = start + (ulong)bytes.Length; }
            internal void Require(bool condition) { if (!condition) throw new InvalidOperationException("S2 fixed stub shape"); }
            internal Instruction Next()
            {
                Require(++_count <= 64); var i = _decoder.Decode();
                Require(!i.IsInvalid && i.Length > 0 && i.NextIP <= _end && !i.HasLockPrefix && !i.HasRepPrefix && !i.HasRepnePrefix && i.SegmentPrefix == Register.None);
                return i;
            }
            internal void None(Mnemonic mnemonic) { var i = Next(); Require(i.Mnemonic == mnemonic && i.OpCount == 0); }
            internal void One(Mnemonic mnemonic, Register register) { var i = Next(); Require(i.Mnemonic == mnemonic && i.OpCount == 1 && i.Op0Kind == OpKind.Register && i.Op0Register == register); }
            internal void Registers(Mnemonic mnemonic, Register a, Register b) { var i = Next(); Require(i.Mnemonic == mnemonic && i.OpCount == 2 && i.Op0Kind == OpKind.Register && i.Op1Kind == OpKind.Register && i.Op0Register == a && i.Op1Register == b); }
            internal void Immediate(Mnemonic mnemonic, Register register, long value)
            { var i = Next(); Require(i.Mnemonic == mnemonic && i.OpCount == 2 && i.Op0Kind == OpKind.Register && i.Op0Register == register && (i.Op1Kind == OpKind.Immediate8to64 || i.Op1Kind == OpKind.Immediate32to64) && unchecked((long)i.GetImmediate(1)) == value); }
            private static bool Stack(Instruction i, int operand, long offset)
            { return i.GetOpKind(operand) == OpKind.Memory && i.MemoryBase == Register.RSP && i.MemoryIndex == Register.None && unchecked((long)i.MemoryDisplacement64) == offset; }
            internal void Store(Register register, int offset) { var i = Next(); Require(i.Code == Code.Mov_rm64_r64 && i.OpCount == 2 && Stack(i, 0, offset) && i.Op1Kind == OpKind.Register && i.Op1Register == register); }
            internal void Load(Register register, int offset) { var i = Next(); Require(i.Code == Code.Mov_r64_rm64 && i.OpCount == 2 && i.Op0Kind == OpKind.Register && i.Op0Register == register && Stack(i, 1, offset)); }
            internal void Lea(Register register, int offset) { var i = Next(); Require(i.Code == Code.Lea_r64_m && i.OpCount == 2 && i.Op0Register == register && Stack(i, 1, offset)); }
        }

        private sealed class NoScope : IDisposable { internal static readonly NoScope Instance = new NoScope(); public void Dispose() { } }
        private sealed class QuietLogger : ILogger
        {
            public IDisposable BeginScope<TState>(TState state) where TState : notnull { return NoScope.Instance; }
            public bool IsEnabled(LogLevel level) { return false; }
            public void Log<TState>(LogLevel level, EventId id, TState state, Exception exception, Func<TState, Exception, string> formatter) { }
        }
        private sealed class CaptureLogger : ILogger
        {
            private readonly S2PreparedStubQualifier _owner;
            internal CaptureLogger(S2PreparedStubQualifier owner) { _owner = owner; }
            public IDisposable BeginScope<TState>(TState state) where TState : notnull { return NoScope.Instance; }
            public bool IsEnabled(LogLevel level) { return level == LogLevel.Information; }
            public void Log<TState>(LogLevel level, EventId id, TState state, Exception exception, Func<TState, Exception, string> formatter) { _owner.Capture(level, id, state, exception); }
        }
    }
}
