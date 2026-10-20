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
        private const int UnitySlots = 3, RawSlots = 4, ConditionBudget = 256, StackBudget = 1024;
        private sealed class RawRecord
        {
            internal readonly char[] Condition = new char[ConditionBudget], Stack = new char[StackBudget];
            internal int ConditionLength, StackLength, ConditionCopied, StackCopied, LogType, Frame, Thread;
            internal long Utc, Stamp;
            internal bool Used, IsUnity, ConditionNull, StackNull, ExactTarget, ConditionPrefixSanitized, StackPrefixSanitized;
        }
        private readonly RawRecord[] _raw = { new RawRecord(), new RawRecord(), new RawRecord(), new RawRecord() };
        private readonly global::UnityEngine.Application.LogCallback _unityCallback;
        private readonly bool _transportContract;
        private readonly string _transportIssue = "event:unavailable";
        private int _unitySlots;
        private long _unityCandidates, _bepCandidates;
        private bool _subscribeAttempted, _binding, _subscribed, _stopped, _detachAttempted, _detached, _detachFailed, _subscriptionFault;
        private bool _subscribedAtFreeze, _bindingAtFreeze, _captureFreezeRecorded;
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
                _unityCallback = OnUnityLog;
                _transportContract = PublicEventMatches(typeof(global::UnityEngine.Application).GetEvent("logMessageReceived", BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly));
                _transportIssue = _transportContract ? "none" : "logMessageReceived:metadata";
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

        internal static bool PublicEventMatches(EventInfo e)
        {
            if (e == null || e.Name != "logMessageReceived" || e.DeclaringType != typeof(global::UnityEngine.Application) ||
                e.EventHandlerType != typeof(global::UnityEngine.Application.LogCallback)) return false;
            var add = e.GetAddMethod(false); var remove = e.GetRemoveMethod(false);
            var invoke = e.EventHandlerType.GetMethod("Invoke");
            if (add == null || remove == null || !add.IsPublic || !remove.IsPublic || !add.IsStatic || !remove.IsStatic ||
                add.DeclaringType != e.DeclaringType || remove.DeclaringType != e.DeclaringType || add.ReturnType != typeof(void) || remove.ReturnType != typeof(void) ||
                invoke == null || !invoke.IsPublic || invoke.IsStatic || invoke.DeclaringType != e.EventHandlerType || invoke.ReturnType != typeof(void)) return false;
            var ap = add.GetParameters(); var rp = remove.GetParameters();
            if (ap.Length != 1 || rp.Length != 1 || ap[0].ParameterType != e.EventHandlerType || rp[0].ParameterType != e.EventHandlerType) return false;
            var p = invoke.GetParameters();
            return p.Length == 3 && p[0].ParameterType == typeof(string) && p[1].ParameterType == typeof(string) && p[2].ParameterType == typeof(global::UnityEngine.LogType);
        }
        internal void SubscribeG0()
        {
            lock (_gate)
            {
                if (_subscribeAttempted || _written || _stopped || !_transportContract) return;
                _subscribeAttempted = true; _binding = true;
            }
            bool added = false;
            try { global::UnityEngine.Application.logMessageReceived += _unityCallback; added = true; }
            catch { _fault = true; _subscriptionFault = true; }
            finally
            {
                bool remove;
                lock (_gate) { _binding = false; _subscribed = added; remove = _stopped || _written || !added; }
                // Even a throwing add may have published the delegate first.
                if (remove) RemoveOwnedCallback();
            }
        }
        internal void StopG0()
        {
            bool remove;
            lock (_gate)
            {
                if (!_captureFreezeRecorded)
                {
                    _captureFreezeRecorded = true; _subscribedAtFreeze = _subscribed; _bindingAtFreeze = _binding;
                }
                _stopped = true; remove = _subscribeAttempted && !_binding;
            }
            if (remove) RemoveOwnedCallback();
        }
        private void RemoveOwnedCallback()
        {
            lock (_gate) { if (_detachAttempted || !_subscribeAttempted) return; _detachAttempted = true; }
            try
            {
                global::UnityEngine.Application.logMessageReceived -= _unityCallback;
                lock (_gate) { _subscribed = false; _detached = true; }
            }
            catch { _fault = true; _detachFailed = true; }
        }
        private void OnUnityLog(string condition, string stackTrace, global::UnityEngine.LogType type)
        {
            try { ObserveUnityLog(condition, stackTrace, type, SelfTestDriver.FrameNumber, DateTime.UtcNow.Ticks,
                LogCapture.Clock.ElapsedTicks, System.Threading.Thread.CurrentThread.ManagedThreadId); }
            catch { _fault = true; }
        }
        private static bool HasFrames(string text)
        {
            if (text == null || text.Length > OutputLimit) return false;
            if (HasUnityCallbackFrames(text)) return true;
            const string first = "  at CrusaderDE.MainViewModel.CrossThreadRolloverUpdate () [";
            int a = text.StartsWith(first, StringComparison.Ordinal) ? 0 : text.IndexOf("\n  at CrusaderDE.MainViewModel.CrossThreadRolloverUpdate () [", StringComparison.Ordinal);
            int b = text.IndexOf("\n  at FatControler.Update () [", StringComparison.Ordinal);
            return a >= 0 && b > a;
        }
        // The separately captured Unity callback uses complete frame lines, not
        // unity.log's rendered Mono trace. Keep this actual two-frame grammar
        // strict: exact signatures/order, equal 32-hex module IDs and LF endings.
        private static bool HasUnityCallbackFrames(string text)
        {
            const string first = "CrusaderDE.MainViewModel.CrossThreadRolloverUpdate () (at <";
            const string second = "FatControler.Update () (at <";
            const string ending = ">:0)\n";
            int firstId = first.Length;
            int secondStart = firstId + 32 + ending.Length;
            int secondId = secondStart + second.Length;
            if (text.Length != secondId + 32 + ending.Length ||
                string.CompareOrdinal(text, 0, first, 0, first.Length) != 0 ||
                string.CompareOrdinal(text, firstId + 32, ending, 0, ending.Length) != 0 ||
                string.CompareOrdinal(text, secondStart, second, 0, second.Length) != 0 ||
                string.CompareOrdinal(text, secondId + 32, ending, 0, ending.Length) != 0) return false;
            for (int i = 0; i < 32; i++)
            {
                char c = text[firstId + i];
                if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F'))) return false;
            }
            return string.CompareOrdinal(text, firstId, text, secondId, 32) == 0;
        }
        internal static bool MatchesUnity(string condition, string stackTrace) => condition != null && condition.Length <= OutputLimit &&
            condition.StartsWith("NullReferenceException:", StringComparison.Ordinal) && (HasFrames(condition) || HasFrames(stackTrace));

        // Fixed startup-owned char buffers; no input string or game object retained.
        // ASCII JSON escaping makes these exact UTF8 byte budgets. Valid UTF16
        // pairs stay together; unpaired copied-prefix units are replaced+flagged.
        // No formatting or unbounded tail scan is done in the callback.
        private static int EscapedCost(char c) => c == '"' || c == '\\' ? 2 : c < 0x20 || c >= 0x7f ? 6 : 1;
        private static int CopyBounded(string value, char[] into, int budget, out bool prefixSanitized)
        {
            prefixSanitized = false;
            if (value == null) return 0;
            int copied = 0, bytes = 0;
            while (copied < value.Length && copied < into.Length)
            {
                char c = value[copied];
                bool pair = char.IsHighSurrogate(c) && copied + 1 < value.Length && char.IsLowSurrogate(value[copied + 1]);
                if (pair)
                {
                    // Escape both code units together, or stop before either one.
                    if (copied + 1 >= into.Length || bytes + 12 > budget) break;
                    into[copied] = c; into[copied + 1] = value[copied + 1];
                    bytes += 12; copied += 2; continue;
                }
                bool unpaired = char.IsSurrogate(c);
                if (unpaired) c = '\ufffd';
                int cost = EscapedCost(c); if (bytes + cost > budget) break;
                bytes += cost; into[copied++] = c;
                if (unpaired) prefixSanitized = true;
            }
            return copied;
        }
        private static void Raw(RawRecord r, bool unity, string condition, string stack, int type, bool exact, int frame, long utc, long stamp, int thread)
        {
            r.Used = true; r.IsUnity = unity; r.LogType = type; r.ExactTarget = exact;
            r.ConditionNull = condition == null; r.StackNull = stack == null;
            r.ConditionLength = condition == null ? 0 : condition.Length; r.StackLength = stack == null ? 0 : stack.Length;
            r.ConditionCopied = CopyBounded(condition, r.Condition, ConditionBudget, out r.ConditionPrefixSanitized);
            r.StackCopied = CopyBounded(stack, r.Stack, StackBudget, out r.StackPrefixSanitized);
            r.Frame = frame; r.Utc = utc; r.Stamp = stamp; r.Thread = thread;
        }
        internal void ObserveBepInExLog(string source, string level, string text, int frame, long utc, long stamp, int thread)
        {
            try
            {
                if (source != "Unity Log" || (level != "Error" && level != "Fatal")) return;
                lock (_gate)
                {
                    if (_written || _stopped) return;
                    if (_bepCandidates < long.MaxValue) _bepCandidates++;
                    if (!_raw[3].Used) Raw(_raw[3], false, text, null, 0, Matches(source, level, text), frame, utc, stamp, thread);
                }
            }
            catch { _fault = true; }
        }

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
                    if (_written || _stopped || (_seen && _afterCount == PostLimit)) return;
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

        // Supported Unity callback core before lossy BepInEx conversion. Strict
        // target classification still runs after raw slots fill. No logging or IO.
        internal void ObserveUnityLog(string condition, string stackTrace, global::UnityEngine.LogType type, int frame, long utc, long stamp, int thread)
        {
            try
            {
                if (type != global::UnityEngine.LogType.Error && type != global::UnityEngine.LogType.Assert && type != global::UnityEngine.LogType.Exception) return;
                lock (_gate)
                {
                    if (_written || _stopped) return;
                    bool exact = MatchesUnity(condition, stackTrace);
                    if (_unityCandidates < long.MaxValue) _unityCandidates++;
                    if (_unitySlots < UnitySlots) Raw(_raw[_unitySlots++], true, condition, stackTrace, (int)type, exact, frame, utc, stamp, thread);
                    if (!exact) return;
                    if (_matches < int.MaxValue) _matches++;
                    if (_seen) return;
                    _seen = true; _noPreSample = _recentCount == 0;
                    if (_ownerThread != 0 && _ownerThread != thread) _otherThread = true;
                    if (stamp < _lastStamp || frame < _lastFrame) _outOfOrder = true;
                    FreezeRecent();
                    _atLog = new Sample { Frame = frame, Utc = utc, Stamp = stamp, Thread = thread, ReadScope = 3 };
                    if (!_contract || !_transportContract) return;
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
        private static void Quoted(StringBuilder s, char[] chars, int count)
        {
            const string hex = "0123456789abcdef";
            s.Append('"');
            for (int i = 0; i < count; i++)
            {
                char c = chars[i];
                if (c == '"' || c == '\\') { s.Append('\\').Append(c); }
                else if (c < 0x20 || c >= 0x7f) s.Append("\\u").Append(hex[(c >> 12) & 15]).Append(hex[(c >> 8) & 15]).Append(hex[(c >> 4) & 15]).Append(hex[c & 15]);
                else s.Append(c);
            }
            s.Append('"');
        }
        private string Format(bool includeRaw, bool budgetTruncated, bool fault)
        {
            bool transition = false;
            if (_seen)
            {
                for (int i = 0; i < _beforeCount; i++) transition |= !SameState(_before[i], _atLog);
                for (int i = 0; i < _afterCount; i++) transition |= !SameState(_atLog, _after[i]);
            }
            bool unavailable = !_contract || !_transportContract || !_subscribeAttempted || _subscriptionFault || _detachFailed || !_detached || _bindingAtFreeze;
            bool inconclusive = unavailable || fault || !_seen || !_scalars || transition || _inconsistentSample || _otherThread || _outOfOrder ||
                _noPreSample || _beforeCount < RecentLimit || _afterCount < PostLimit;
            string status = unavailable ? "unavailable" : !_seen ? "no-match" : inconclusive ? "partial" : "complete";
            var s = new StringBuilder(8192);
            s.Append("{\"schema\":\"startup_rollover_field_witness/2\",\"contract_available\":").Append(B(_contract));
            s.Append(",\"contract_issue\":\"").Append(_contractIssue);
            s.Append("\"");
            s.Append(",\"transport_contract_available\":").Append(B(_transportContract));
            s.Append(",\"transport_issue\":\"").Append(_transportIssue);
            s.Append("\"");
            s.Append(",\"subscription_attempted\":").Append(B(_subscribeAttempted));
            s.Append(",\"subscribed_at_freeze\":").Append(B(_subscribedAtFreeze));
            s.Append(",\"subscription_pending_at_freeze\":").Append(B(_bindingAtFreeze));
            s.Append(",\"detached\":").Append(B(_detached));
            s.Append(",\"detach_failed\":").Append(B(_detachFailed));
            s.Append(",\"status\":\"").Append(status);
            s.Append("\"");
            s.Append(",\"output_budget_truncated\":").Append(B(budgetTruncated));
            s.Append(",\"diagnostic_fault\":").Append(B(fault));
            s.Append(",\"target_seen\":").Append(B(_seen));
            s.Append(",\"matching_logs\":").Append(D(_matches));
            s.Append(",\"samples\":").Append(D(_samples));
            s.Append(",\"recent_count\":").Append(D(_beforeCount));
            s.Append(",\"post_count\":").Append(D(_afterCount));
            s.Append(",\"owner_managed_thread\":").Append(D(_ownerThread));
            s.Append(",\"other_thread\":").Append(B(_otherThread));
            s.Append(",\"out_of_order\":").Append(B(_outOfOrder));
            s.Append(",\"no_pre_sample\":").Append(B(_noPreSample));
            s.Append(",\"inconsistent_sample\":").Append(B(_inconsistentSample));
            s.Append(",\"state_transition\":").Append(B(transition));
            s.Append(",\"inconclusive\":").Append(B(inconclusive));
            s.Append(",\"stopwatch_frequency\":").Append(D(Stopwatch.Frequency));
            s.Append(",\"event_read_ticks\":").Append(D(_eventReadDuration));
            s.Append(",\"read_scope_key\":\"0=flag-not-loaded;1=existing-ReadLoaded-result;2=callback-private-field;3=unavailable\"");
            s.Append(",\"identity_scope\":\"runtime identity hash tags may collide; no game object retained\"");
            s.Append(",\"time_scope\":\"Unity logging callback after report, not throw-time; fields read separately, not atomic\"");
            s.Append(",\"text_scope\":\"lengths are original UTF16 code units; valid pairs stay together; copied-prefix unpaired units become U+FFFD with a flag; truncated-tail validity is unknown\"");
            s.Append(",\"recent\":[");
            for (int i = 0; i < _beforeCount; i++) { if (i != 0) s.Append(','); Row(s, _before[i]); }
            s.Append("],\"at_log\":");
            if (_seen) Row(s, _atLog); else s.Append("null");
            s.Append(",\"post\":[");
            for (int i = 0; i < _afterCount; i++) { if (i != 0) s.Append(','); Row(s, _after[i]); }
            s.Append("],\"scalars_available\":").Append(B(_scalars));
            s.Append(",\"show_hud_troops\":").Append(_scalars ? B(_showTroops) : "null");
            s.Append(",\"structure\":").Append(_scalars ? D(_structValue) : "null");
            s.Append(",\"siege_structure\":").Append(_scalars ? D(_siegeValue) : "null");
            s.Append(",\"string_null\":").Append(_scalars ? B(_stringNull) : "null");
            s.Append(",\"string_length\":").Append(_scalars && !_stringNull ? D(_stringLength) : "null");
            s.Append(",\"unity_candidate_count\":").Append(D(_unityCandidates));
            s.Append(",\"bepinex_candidate_count\":").Append(D(_bepCandidates));
            s.Append(",\"transport_candidates\":[");
            bool comma = false;
            for (int i = 0; i < RawSlots; i++)
            {
                RawRecord r = _raw[i]; if (!r.Used) continue;
                if (comma) s.Append(','); comma = true;
            s.Append("{\"origin\":\"").Append(r.IsUnity ? "unity-preconversion" : "bepinex-converted");
            s.Append("\"");
            s.Append(",\"log_type\":").Append(r.IsUnity ? D(r.LogType) : "null");
            s.Append(",\"frame\":").Append(D(r.Frame));
            s.Append(",\"utc_ticks\":").Append(D(r.Utc));
            s.Append(",\"clock_ticks\":").Append(D(r.Stamp));
            s.Append(",\"managed_thread\":").Append(D(r.Thread));
            s.Append(",\"exact_target\":").Append(B(r.ExactTarget));
            s.Append(",\"condition_null\":").Append(B(r.ConditionNull));
            s.Append(",\"stack_null\":").Append(B(r.StackNull));
            s.Append(",\"condition_original_length\":").Append(D(r.ConditionLength));
            s.Append(",\"stack_original_length\":").Append(D(r.StackLength));
            s.Append(",\"condition_truncated\":").Append(B(r.ConditionCopied < r.ConditionLength));
            s.Append(",\"stack_truncated\":").Append(B(r.StackCopied < r.StackLength));
            s.Append(",\"condition_prefix_sanitized\":").Append(B(r.ConditionPrefixSanitized));
            s.Append(",\"stack_prefix_sanitized\":").Append(B(r.StackPrefixSanitized));
            s.Append(",\"omitted_by_output_budget\":").Append(B(!includeRaw));
            s.Append(",\"condition_text\":");
                if (includeRaw && !r.ConditionNull) Quoted(s, r.Condition, r.ConditionCopied); else s.Append("null");
            s.Append(",\"stack_text\":");
                if (includeRaw && !r.StackNull) Quoted(s, r.Stack, r.StackCopied); else s.Append("null");
                s.Append('}');
            }
            return s.Append("]}\n").ToString();
        }
        internal bool WriteOnce(string path)
        {
            try
            {
                lock (_gate)
                {
                    if (_written) return false;
                    _written = true; _stopped = true;
                    if (!_captureFreezeRecorded)
                    {
                        _captureFreezeRecorded = true; _subscribedAtFreeze = _subscribed; _bindingAtFreeze = _binding;
                    }
                    if (!_seen) FreezeRecent();
                }
                StopG0();
                var utf8 = new UTF8Encoding(false);
                byte[] bytes = utf8.GetBytes(Format(true, false, _fault));
                if (bytes.Length > OutputLimit) bytes = utf8.GetBytes(Format(false, true, _fault));
                // Never discard the whole artifact because an input was large.
                if (bytes.Length > OutputLimit) bytes = utf8.GetBytes("{\"schema\":\"startup_rollover_field_witness/2\",\"status\":\"unavailable\",\"output_budget_truncated\":true,\"inconclusive\":true}\n");
                File.WriteAllBytes(path, bytes);
                return true;
            }
            catch { _fault = true; StopG0(); return false; }
        }
    }
}
