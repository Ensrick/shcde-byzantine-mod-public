using System;
using System.Collections.Generic;
using System.Reflection;
using System.Threading;

namespace ByzantinePreview
{
    /// <summary>
    /// 0.1.18.1: Preview's speech front end on APIShared's unit-voice broker (APIShared_Serp 0.47 or newer,
    /// written against 0.73.4). APIShared then owns the native speech dispatcher (0x3BC0) and output (0xEDF0);
    /// Preview registers one Pre rule for the Troop.Dispatcher source and keeps every routing decision
    /// (exact Hoplite, ByzantineUnits families, Border Rider, Hospitaller and later postfixes) in
    /// HopliteAudioRuntime. Bound by reflection only: Preview has no compile-time APIShared reference, so it
    /// still loads with APIShared absent or older, and then keeps its own native route.
    /// Pure .NET on purpose: tests bind this class against the real APIShared.dll without Unity or the game.
    /// </summary>
    internal sealed class ApiSharedVoiceRoute
    {
        internal const string PluginGuid = "APIShared_Serp";
        internal const string AssemblyName = "APIShared";
        internal const string SourceKey = "Troop.Dispatcher";
        internal const string OwnerGuid = "ByzantinePreview";
        internal const string RegistrationId = "byzantine.speech";
        internal const int SelectionSituation = 1; // UnitVoiceSituation.Selection

        /// <summary>One speech request as APIShared reports it, copied out of its event arguments.</summary>
        internal sealed class Request
        {
            internal int RequestedUnitType, Channel, Situation;
            internal string OriginalPath, SourceKey;
            internal bool IgnoreSpeechMuting, IgnorePauseState;
        }

        private readonly Func<Request, string> route;
        private readonly Action<Request, string> play;
        private readonly Action<string> warn;
        private PropertyInfo contextProperty, sourceProperty, requestedProperty, pathProperty, channelProperty,
            mutingProperty, pauseProperty, situationProperty, sourceKeyProperty, skipProperty;
        private object registration;
        private MethodInfo setEnabled;
        private Assembly assembly;
        private Type events;
        private long routed, kept, unknownType, faults;

        internal string Version { get; private set; }
        internal string Diagnostic { get; private set; }
        internal long Routed => Interlocked.Read(ref routed);
        internal long Kept => Interlocked.Read(ref kept);
        internal long UnknownType => Interlocked.Read(ref unknownType);
        internal long Faults => Interlocked.Read(ref faults);

        private ApiSharedVoiceRoute(Func<Request, string> route, Action<Request, string> play, Action<string> warn)
        {
            this.route = route; this.play = play; this.warn = warn;
        }

        /// <summary>The loaded APIShared assembly, or null. Never loads anything itself.</summary>
        internal static Assembly FindLoaded()
        {
            foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
                if (string.Equals(assembly.GetName().Name, AssemblyName, StringComparison.Ordinal)) return assembly;
            return null;
        }

        /// <summary>
        /// Binds and registers when APIShared's broker is present and its Troop.Dispatcher source is ready.
        /// Returns null with the reason otherwise; the caller then keeps its native route (whose own prologue
        /// guards refuse if another owner already holds the speech entries).
        /// </summary>
        internal static ApiSharedVoiceRoute TryCreate(Assembly apiShared, Func<Request, string> route,
            Action<Request, string> play, Action<string> warn, out string reason)
        {
            ApiSharedVoiceRoute bound = TryBind(apiShared, route, play, warn, out reason);
            return bound != null && bound.SourceReady(out reason) && bound.TryRegister(out reason) ? bound : null;
        }

        /// <summary>Step 1: resolve every member this route uses; registers nothing.</summary>
        internal static ApiSharedVoiceRoute TryBind(Assembly apiShared, Func<Request, string> route,
            Action<Request, string> play, Action<string> warn, out string reason)
        {
            if (apiShared == null) { reason = "APIShared is not loaded"; return null; }
            if (route == null || play == null) throw new ArgumentNullException(route == null ? nameof(route) : nameof(play));
            Type events = apiShared.GetType("APIShared.Audio.UnitVoiceEvents", false);
            if (events == null) { reason = "APIShared " + apiShared.GetName().Version + " has no UnitVoiceEvents (needs 0.47.0 or newer)"; return null; }
            var bound = new ApiSharedVoiceRoute(route, play, warn) { Version = apiShared.GetName().Version?.ToString(), assembly = apiShared, events = events };
            try { return bound.Bind(apiShared, events, out reason) ? bound : null; }
            catch (Exception ex) { reason = "APIShared unit voice binding failed: " + Inner(ex).Message; return null; }
        }

        /// <summary>Step 2: APIShared's own readiness for the Troop.Dispatcher source (false before its runtime starts).</summary>
        internal bool SourceReady(out string reason)
        {
            try
            {
                MethodInfo available = events.GetMethod("IsSourceAvailable", BindingFlags.Public | BindingFlags.Static, null, new[] { typeof(string) }, null);
                MethodInfo diagnostic = events.GetMethod("GetSourceDiagnostic", BindingFlags.Public | BindingFlags.Static, null, new[] { typeof(string) }, null);
                if (available == null || available.ReturnType != typeof(bool)) { reason = "UnitVoiceEvents.IsSourceAvailable(string) missing"; return false; }
                if ((bool)available.Invoke(null, new object[] { SourceKey })) { reason = null; return true; }
                reason = SourceKey + " unavailable: " + (diagnostic?.Invoke(null, new object[] { SourceKey }) ?? "no diagnostic");
                return false;
            }
            catch (Exception ex) { reason = "APIShared unit voice readiness failed: " + Inner(ex).Message; return false; }
        }

        /// <summary>Step 3: one registration, restricted to the Troop.Dispatcher source.</summary>
        internal bool TryRegister(out string reason)
        {
            try { return Register(assembly, events, out reason); }
            catch (Exception ex) { reason = "APIShared unit voice registration failed: " + Inner(ex).Message; return false; }
        }

        private static Exception Inner(Exception ex) => ex is TargetInvocationException t && t.InnerException != null ? t.InnerException : ex;

        private bool Bind(Assembly apiShared, Type events, out string reason)
        {
            Type pre = apiShared.GetType("APIShared.Audio.UnitVoicePreEventArgs", false);
            Type context = apiShared.GetType("APIShared.Audio.UnitVoiceContext", false);
            Type source = apiShared.GetType("APIShared.Audio.UnitVoiceSource", false);
            if (pre == null || context == null || source == null) { reason = "unit voice contract types missing"; return false; }
            const BindingFlags instance = BindingFlags.Public | BindingFlags.Instance;
            contextProperty = Property(pre, "Context", context, instance);
            skipProperty = pre.GetProperty("SkipOriginalFunction", instance);
            sourceProperty = Property(context, "Source", source, instance);
            pathProperty = Property(context, "OriginalPath", typeof(string), instance);
            channelProperty = Property(context, "Channel", typeof(int), instance);
            mutingProperty = Property(context, "IgnoreSpeechMuting", typeof(bool), instance);
            pauseProperty = Property(context, "IgnorePauseState", typeof(bool), instance);
            requestedProperty = Property(source, "RequestedUnitType", typeof(int?), instance);
            sourceKeyProperty = Property(source, "SourceKey", typeof(string), instance);
            situationProperty = source.GetProperty("Situation", instance);
            var missing = new List<string>();
            if (contextProperty == null) missing.Add("Pre.Context");
            if (skipProperty == null || skipProperty.PropertyType != typeof(bool) || !skipProperty.CanWrite || !skipProperty.CanRead) missing.Add("Pre.SkipOriginalFunction");
            if (sourceProperty == null) missing.Add("Context.Source");
            if (pathProperty == null) missing.Add("Context.OriginalPath");
            if (channelProperty == null) missing.Add("Context.Channel");
            if (mutingProperty == null) missing.Add("Context.IgnoreSpeechMuting");
            if (pauseProperty == null) missing.Add("Context.IgnorePauseState");
            if (requestedProperty == null) missing.Add("Source.RequestedUnitType");
            if (sourceKeyProperty == null) missing.Add("Source.SourceKey");
            if (situationProperty == null || !situationProperty.PropertyType.IsEnum) missing.Add("Source.Situation");
            reason = missing.Count == 0 ? null : "unit voice contract differs: " + string.Join(", ", missing);
            return missing.Count == 0;
        }

        private static PropertyInfo Property(Type type, string name, Type expected, BindingFlags flags)
        {
            PropertyInfo property = type.GetProperty(name, flags);
            return property != null && property.PropertyType == expected && property.CanRead ? property : null;
        }

        private bool Register(Assembly apiShared, Type events, out string reason)
        {
            Type selectionType = apiShared.GetType("APIShared.Audio.UnitVoiceSelection", false);
            Type preType = apiShared.GetType("APIShared.Audio.UnitVoicePreEventArgs", false);
            Type postType = apiShared.GetType("APIShared.Audio.UnitVoicePostEventArgs", false);
            Type registrationType = apiShared.GetType("APIShared.Audio.UnitVoiceRegistration", false);
            if (selectionType == null || postType == null || registrationType == null) { reason = "unit voice registration types missing"; return false; }
            MethodInfo create = null;
            foreach (MethodInfo method in selectionType.GetMethods(BindingFlags.Public | BindingFlags.Static))
                if (method.Name == "TryCreate" && method.ReturnType == typeof(bool) && method.GetParameters().Length >= 3 &&
                    method.GetParameters()[2].Name == "sourceKeys" && method.GetParameters()[2].ParameterType == typeof(IEnumerable<string>))
                { create = method; break; }
            if (create == null) { reason = "UnitVoiceSelection.TryCreate(out, out, sourceKeys, ...) missing"; return false; }
            var createArgs = new object[create.GetParameters().Length];
            for (int i = 3; i < createArgs.Length; i++) createArgs[i] = null; // every other dimension unrestricted
            createArgs[2] = new[] { SourceKey };
            if (!(bool)create.Invoke(null, createArgs)) { reason = "source selection refused: " + createArgs[1]; return false; }
            object selection = createArgs[0];

            Type preAction = typeof(Action<>).MakeGenericType(preType);
            Type postAction = typeof(Action<>).MakeGenericType(postType);
            MethodInfo register = events.GetMethod("TryRegister", BindingFlags.Public | BindingFlags.Static, null,
                new[] { typeof(string), typeof(string), selectionType, preAction, postAction,
                        registrationType.MakeByRefType(), typeof(string).MakeByRefType(), typeof(int) }, null);
            if (register == null || register.ReturnType != typeof(bool)) { reason = "UnitVoiceEvents.TryRegister(selection overload) missing"; return false; }
            // Contravariant binding: OnPre(object) receives the UnitVoicePreEventArgs instance.
            Delegate pre = Delegate.CreateDelegate(preAction, this,
                typeof(ApiSharedVoiceRoute).GetMethod(nameof(OnPre), BindingFlags.NonPublic | BindingFlags.Instance));
            var args = new object[] { OwnerGuid, RegistrationId, selection, pre, null, null, null, 0 };
            if (!(bool)register.Invoke(null, args)) { reason = "registration refused: " + args[6]; return false; }
            registration = args[5];
            setEnabled = registrationType.GetMethod("SetEnabled", BindingFlags.Public | BindingFlags.Instance, null, new[] { typeof(bool) }, null);
            Diagnostic = (string)events.GetProperty("Diagnostic", BindingFlags.Public | BindingFlags.Static)?.GetValue(null);
            reason = null;
            return true;
        }

        /// <summary>APIShared Pre, on the Unity thread. Same decisions as the native route, made at playback time.</summary>
        private void OnPre(object args)
        {
            Request request;
            try
            {
                object context = contextProperty.GetValue(args);
                object source = sourceProperty.GetValue(context);
                object requested = requestedProperty.GetValue(source);
                if (requested == null) { Interlocked.Increment(ref unknownType); return; }
                request = new Request
                {
                    RequestedUnitType = (int)requested,
                    OriginalPath = (string)pathProperty.GetValue(context),
                    Channel = (int)channelProperty.GetValue(context),
                    IgnoreSpeechMuting = (bool)mutingProperty.GetValue(context),
                    IgnorePauseState = (bool)pauseProperty.GetValue(context),
                    Situation = Convert.ToInt32(situationProperty.GetValue(source)),
                    SourceKey = (string)sourceKeyProperty.GetValue(source),
                };
            }
            catch (Exception ex) { Fault("Byzantine speech request unreadable; native speech kept: " + ex.Message); return; }
            if (request.OriginalPath == null || !string.Equals(request.SourceKey, SourceKey, StringComparison.Ordinal))
            { Interlocked.Increment(ref kept); return; }
            string replacement;
            // As the native route: a routing failure keeps the native line.
            try { replacement = route(request); }
            catch (Exception ex) { Fault("Byzantine speech routing failed; native speech kept: " + ex.Message); return; }
            if (replacement == null) { Interlocked.Increment(ref kept); return; }
            skipProperty.SetValue(args, true); // this native presentation is replaced, not added to
            Interlocked.Increment(ref routed);
            try { play(request, replacement); }
            catch (Exception ex) { Fault("Byzantine speech playback failed: " + ex.Message); }
        }

        private void Fault(string message)
        {
            if (Interlocked.Increment(ref faults) <= 8) warn?.Invoke(message);
        }

        /// <summary>Logical deactivation; APIShared keeps registrations and hooks until process exit.</summary>
        internal void Disable()
        {
            try { if (registration != null) setEnabled?.Invoke(registration, new object[] { false }); }
            catch (Exception ex) { warn?.Invoke("APIShared voice rule could not be disabled: " + ex.Message); }
        }
    }
}
