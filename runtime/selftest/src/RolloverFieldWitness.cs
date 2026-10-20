using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Text;

namespace ByzantineSelfTest
{
    // Passive diagnostic only. Fixed value records retain no VM/HUD/string object.
    internal sealed class RolloverFieldWitness
    {
        internal const int RecentLimit = 16, PostLimit = 4, OutputLimit = 16384;
        private struct Sample
        {
            internal long Utc, Stamp;
            internal int Frame, Thread, VmId, HudId, ReadScope;
            internal bool Loaded, VmNull, HudNull;
        }
        private readonly object _gate = new object();
        private readonly Sample[] _recent = new Sample[RecentLimit], _before = new Sample[RecentLimit], _after = new Sample[PostLimit];
        private readonly FieldInfo _instance, _show, _structure, _siege, _text;
        private readonly bool _contract;
        private readonly string _contractIssue = "constructor:unavailable";
        private int _next, _recentCount, _beforeCount, _afterCount, _ownerThread, _matches;
        private long _samples, _lastStamp;
        private int _lastFrame = -1;
        private bool _seen, _written, _otherThread, _outOfOrder, _noPreSample, _inconsistentSample;
        private volatile bool _fault;
        private Sample _atLog;
        private bool _scalars, _showTroops, _stringNull;
        private int _structValue, _siegeValue, _stringLength;
        private long _eventReadDuration;

        internal RolloverFieldWitness()
        {
            try
            {
                var t = typeof(global::CrusaderDE.MainViewModel);
                const BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly;
                _instance = t.GetField("instance", flags);
                _show = t.GetField("_show_HUD_Troops", flags);
                _structure = t.GetField("xThreadStruct", flags);
                _siege = t.GetField("xThreadSiegeStruct", flags);
                _text = t.GetField("xThreadString", flags);
                _contractIssue = !FieldMatches(_instance, t, t, true, true) ? "instance:metadata" :
                    !FieldMatches(t.GetField("viewModelLoaded", flags), t, typeof(bool), true, false) ? "viewModelLoaded:metadata" :
                    !FieldMatches(t.GetField("HUDmain", flags), t, typeof(global::CrusaderDE.HUD_Main), false, false) ? "HUDmain:metadata" :
                    !FieldMatches(_show, t, typeof(bool), false, true) ? "_show_HUD_Troops:metadata" :
                    !FieldMatches(_structure, t, typeof(int), false, true) ? "xThreadStruct:metadata" :
                    !FieldMatches(_siege, t, typeof(int), false, true) ? "xThreadSiegeStruct:metadata" :
                    !FieldMatches(_text, t, typeof(string), false, true) ? "xThreadString:metadata" : "none";
                _contract = _contractIssue == "none";
            }
            catch { _fault = true; }
        }

        internal static bool FieldMatches(FieldInfo f, Type owner, Type value, bool isStatic, bool isPrivate) =>
            f != null && f.DeclaringType == owner && f.FieldType == value && f.IsStatic == isStatic &&
            (isPrivate ? f.IsPrivate : f.IsPublic);

        internal static bool Matches(string source, string level, string text) =>
            source == "Unity Log" && (level == "Error" || level == "Fatal") && text != null && text.Length <= OutputLimit &&
            text.StartsWith("NullReferenceException:", StringComparison.Ordinal) &&
            text.IndexOf("\n  at CrusaderDE.MainViewModel.CrossThreadRolloverUpdate () [", StringComparison.Ordinal) >= 0 &&
            text.IndexOf("\n  at FatControler.Update () [", StringComparison.Ordinal) >
                text.IndexOf("\n  at CrusaderDE.MainViewModel.CrossThreadRolloverUpdate () [", StringComparison.Ordinal);

        private static Sample Take(global::CrusaderDE.MainViewModel vm, bool loaded, int frame, long utc, long stamp, int thread, int scope)
        {
            bool absent = ReferenceEquals(vm, null);
            object hud = absent ? null : vm.HUDmain;
            return new Sample { Loaded = loaded, VmNull = absent, HudNull = ReferenceEquals(hud, null),
                VmId = absent ? 0 : RuntimeHelpers.GetHashCode(vm), HudId = ReferenceEquals(hud, null) ? 0 : RuntimeHelpers.GetHashCode(hud),
                Frame = frame, Utc = utc, Stamp = stamp, Thread = thread, ReadScope = scope };
        }

        // Reuses Tick's existing ReadLoaded result. No private scalar reflection,
        // new object, string formatting, list growth or retained reference per sample.
        internal void Observe(global::CrusaderDE.MainViewModel vm, bool loaded, int frame, long utc, long stamp, int thread)
        {
            try
            {
                lock (_gate)
                {
                    if (_written || (_seen && _afterCount == PostLimit)) return;
                    _samples++;
                    if (!_contract) return;
                    if (_ownerThread == 0) _ownerThread = thread;
                    else if (_ownerThread != thread) _otherThread = true;
                    if (stamp < _lastStamp || frame < _lastFrame || (_seen && (stamp < _atLog.Stamp || frame < _atLog.Frame))) _outOfOrder = true;
                    _lastStamp = stamp; _lastFrame = frame;
                    Sample value = Take(vm, loaded, frame, utc, stamp, thread, 1);
                    if (!value.Loaded && !value.VmNull) _inconsistentSample = true;
                    if (_seen) _after[_afterCount++] = value;
                    else { _recent[_next] = value; _next = (_next + 1) % RecentLimit; if (_recentCount < RecentLimit) _recentCount++; }
                }
            }
            catch { _fault = true; }
        }

        // Called after the logger's existing text conversion, before its existing
        // Byzantine-only filter. No logging, file write or verdict mutation here.
        internal void ObserveLog(string source, string level, string text, int frame, long utc, long stamp, int thread)
        {
            try
            {
                if (!Matches(source, level, text)) return;
                lock (_gate)
                {
                    if (_written) return;
                    if (_matches < int.MaxValue) _matches++;
                    if (_seen) return;
                    _seen = true; _noPreSample = _recentCount == 0;
                    if (_ownerThread != 0 && _ownerThread != thread) _otherThread = true;
                    if (stamp < _lastStamp || frame < _lastFrame) _outOfOrder = true;
                    FreezeRecent();
                    _atLog = new Sample { Frame = frame, Utc = utc, Stamp = stamp, Thread = thread, ReadScope = 3 };
                    if (!_contract) return;
                    long begin = Stopwatch.GetTimestamp();
                    bool loaded = global::CrusaderDE.MainViewModel.viewModelLoaded;
                    var vm = loaded ? (global::CrusaderDE.MainViewModel)_instance.GetValue(null) : null;
                    _atLog = Take(vm, loaded, frame, utc, stamp, thread, loaded ? 2 : 0);
                    if (!ReferenceEquals(vm, null))
                    {
                        _showTroops = (bool)_show.GetValue(vm);
                        _structValue = (int)_structure.GetValue(vm);
                        _siegeValue = (int)_siege.GetValue(vm);
                        var value = (string)_text.GetValue(vm);
                        _stringNull = value == null; _stringLength = value == null ? 0 : value.Length;
                        _scalars = true;
                    }
                    _eventReadDuration = Stopwatch.GetTimestamp() - begin;
                }
            }
            catch { _fault = true; }
        }

        private static string B(bool value) => value ? "true" : "false";
        private static string D(long value) => value.ToString(CultureInfo.InvariantCulture);
        private static void Row(StringBuilder s, Sample r)
        {
            bool vmRead = r.ReadScope == 1 || r.ReadScope == 2;
            bool hudRead = vmRead && !r.VmNull;
            s.Append("{\"utc_ticks\":").Append(D(r.Utc)).Append(",\"clock_ticks\":").Append(D(r.Stamp))
                .Append(",\"frame\":").Append(D(r.Frame)).Append(",\"managed_thread\":").Append(D(r.Thread))
                .Append(",\"read_scope\":").Append(D(r.ReadScope)).Append(",\"loaded\":").Append(r.ReadScope == 3 ? "null" : B(r.Loaded))
                .Append(",\"vm_null\":").Append(vmRead ? B(r.VmNull) : "null").Append(",\"hud_null\":").Append(hudRead ? B(r.HudNull) : "null")
                .Append(",\"vm_identity_tag\":").Append(vmRead && !r.VmNull ? D(r.VmId) : "null")
                .Append(",\"hud_identity_tag\":").Append(hudRead && !r.HudNull ? D(r.HudId) : "null").Append('}');
        }
        private static bool SameState(Sample a, Sample b)
        {
            if ((a.ReadScope != 1 && a.ReadScope != 2) || (b.ReadScope != 1 && b.ReadScope != 2)) return false;
            return a.Loaded == b.Loaded && a.VmNull == b.VmNull && (a.VmNull ||
                (a.VmId == b.VmId && a.HudNull == b.HudNull && (a.HudNull || a.HudId == b.HudId)));
        }
        private void FreezeRecent()
        {
            _beforeCount = _recentCount;
            int start = (_next - _recentCount + RecentLimit) % RecentLimit;
            for (int i = 0; i < _beforeCount; i++) _before[i] = _recent[(start + i) % RecentLimit];
        }

        // Freeze under the callback gate, then format/write outside it. Producers
        // return after _written. Finish emits available partial counts once only.
        internal bool WriteOnce(string path)
        {
            try
            {
                bool fault;
                lock (_gate)
                {
                    if (_written) return false;
                    _written = true;
                    if (!_seen) FreezeRecent();
                    fault = _fault;
                }
                bool transition = false;
                if (_seen)
                {
                    for (int i = 0; i < _beforeCount; i++) transition |= !SameState(_before[i], _atLog);
                    for (int i = 0; i < _afterCount; i++) transition |= !SameState(_atLog, _after[i]);
                }
                bool inconclusive = !_contract || fault || !_seen || !_scalars || transition || _inconsistentSample || _otherThread || _outOfOrder ||
                    _noPreSample || _beforeCount < RecentLimit || _afterCount < PostLimit;
                var s = new StringBuilder(8192);
                s.Append("{\"schema\":\"startup_rollover_field_witness/1\",\"contract_available\":").Append(B(_contract))
                    .Append(",\"contract_issue\":\"").Append(_contractIssue).Append('"')
                    .Append(",\"diagnostic_fault\":").Append(B(fault)).Append(",\"target_seen\":").Append(B(_seen))
                    .Append(",\"matching_logs\":").Append(D(_matches)).Append(",\"samples\":").Append(D(_samples))
                    .Append(",\"recent_count\":").Append(D(_beforeCount)).Append(",\"post_count\":").Append(D(_afterCount))
                    .Append(",\"owner_managed_thread\":").Append(D(_ownerThread)).Append(",\"other_thread\":").Append(B(_otherThread))
                    .Append(",\"out_of_order\":").Append(B(_outOfOrder)).Append(",\"no_pre_sample\":").Append(B(_noPreSample))
                    .Append(",\"inconsistent_sample\":").Append(B(_inconsistentSample))
                    .Append(",\"state_transition\":").Append(B(transition)).Append(",\"inconclusive\":").Append(B(inconclusive))
                    .Append(",\"stopwatch_frequency\":").Append(D(Stopwatch.Frequency)).Append(",\"event_read_ticks\":").Append(D(_eventReadDuration))
                    .Append(",\"read_scope_key\":\"0=flag-not-loaded;1=existing-ReadLoaded-result;2=callback-private-field;3=unavailable\"")
                    .Append(",\"identity_scope\":\"runtime identity hash tags may collide; no object retained; equal tags do not prove coherence\"")
                    .Append(",\"time_scope\":\"matching text record callback after logging, not throw-time; fields read separately, not atomic\"")
                    .Append(",\"recent\":[");
                for (int i = 0; i < _beforeCount; i++) { if (i != 0) s.Append(','); Row(s, _before[i]); }
                s.Append("],\"at_log\":"); if (_seen) Row(s, _atLog); else s.Append("null");
                s.Append(",\"post\":["); for (int i = 0; i < _afterCount; i++) { if (i != 0) s.Append(','); Row(s, _after[i]); }
                s.Append("],\"scalars_available\":").Append(B(_scalars))
                    .Append(",\"show_hud_troops\":").Append(_scalars ? B(_showTroops) : "null")
                    .Append(",\"structure\":").Append(_scalars ? D(_structValue) : "null")
                    .Append(",\"siege_structure\":").Append(_scalars ? D(_siegeValue) : "null")
                    .Append(",\"string_null\":").Append(_scalars ? B(_stringNull) : "null")
                    .Append(",\"string_length\":").Append(_scalars && !_stringNull ? D(_stringLength) : "null").Append("}\n");
                byte[] bytes = new UTF8Encoding(false).GetBytes(s.ToString());
                if (bytes.Length > OutputLimit) return false;
                File.WriteAllBytes(path, bytes);
                return true;
            }
            catch { _fault = true; return false; }
        }
    }
}
