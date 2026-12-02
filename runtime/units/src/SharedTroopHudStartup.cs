using System;
using System.Diagnostics;
using System.Reflection;
using System.Threading;
using Noesis;

namespace ByzantineUnits
{
    /// <summary>
    /// Owned by the opt-in Unity driver. The provider's readiness callback may run on its
    /// loader thread and only publishes a flag. Capability acquisition and UI work run on Unity.
    /// </summary>
    internal sealed class SharedTroopHudStartup
    {
        internal const string ProviderGuid = "APIShared_Serp";

        private static readonly long WaitTicks = Stopwatch.Frequency * 120L;
        private static readonly long UiRetryTicks = Stopwatch.Frequency / 4;
        private readonly string owner;
        private readonly OwnedTroopHudCategories categories;
        private readonly Func<Func<string, Func<uint, bool>>> readExternalMatchers;
        private Assembly provider;
        private MethodInfo forMod, getHud;
        private object hud, client;
        private long deadline, nextUiAttempt;
        private int terminal;
        private bool retired;

        internal SharedTroopHudStartup(string owner, Func<uint, UnitVariant, bool> isTagged,
            Func<Func<string, Func<uint, bool>>> readExternalMatchers = null)
        {
            this.owner = owner;
            this.readExternalMatchers = readExternalMatchers;
            categories = new OwnedTroopHudCategories(isTagged);
        }

        private void Subscribe()
        {
            Type api = provider.GetType("APIShared.IApiShared", true);
            Type callbackType = typeof(Action<>).MakeGenericType(api);
            Type entry = provider.GetType("APIShared.ApiShared", true);
            Type client = provider.GetType("APIShared.ModApiClient", true);
            Type presentation = provider.GetType("APIShared.IUnitHudPresentationCapability", true);
            Type diagnostic = provider.GetType("APIShared.NativeCapabilityDiagnostic", true);
            MethodInfo whenReady = entry.GetMethod("WhenReady", new[] { callbackType });
            forMod = entry.GetMethod("ForMod", new[] { typeof(string) });
            getHud = client.GetMethod("TryGetUnitHudPresentation",
                new[] { presentation.MakeByRefType(), diagnostic.MakeByRefType() });
            if (whenReady?.ReturnType != typeof(void) || !whenReady.IsStatic ||
                forMod?.ReturnType != client || !forMod.IsStatic || getHud?.ReturnType != typeof(bool) || getHud.IsStatic)
                throw new InvalidOperationException("optional shared HUD readiness contract differs");

            MethodInfo markReady = typeof(SharedTroopHudStartup).GetMethod(nameof(MarkReady),
                BindingFlags.Instance | BindingFlags.NonPublic).MakeGenericMethod(api);
            whenReady.Invoke(null, new object[] { Delegate.CreateDelegate(callbackType, this, markReady) });
        }

        private void MarkReady<T>(T _) => Volatile.Write(ref terminal, 1);

        /// <summary>
        /// The first Unity Update runs after Chainloader completes its synchronous plugin load.
        /// Probe that final inventory once. Give the provider and the UI a shared startup window.
        /// True retires this work item, including refusals. now uses Stopwatch ticks.
        /// </summary>
        internal bool CompleteOnUnityThread(Func<Assembly> findProvider, Func<Func<string, ImageSource>> getImages,
            long now, out string reason)
        {
            reason = null;
            if (retired) return true;
            try
            {
                if (provider == null)
                {
                    provider = findProvider();
                    if (provider == null)
                    {
                        reason = "the optional APIShared plugin is unavailable";
                        return retired = true;
                    }
                    deadline = now + WaitTicks;
                    Subscribe();
                }

                if (now >= deadline)
                {
                    reason = Volatile.Read(ref terminal) == 0
                        ? "timed out waiting for APIShared readiness"
                        : "timed out waiting for the Unity troop HUD";
                    return retired = true;
                }
                if (Volatile.Read(ref terminal) == 0 || now < nextUiAttempt) return false;

                if (hud == null)
                {
                    client = forMod.Invoke(null, new object[] { owner });
                    var answers = new object[2];
                    if (!(bool)getHud.Invoke(client, answers) || answers[0] == null)
                    {
                        object diagnostic = answers[1];
                        reason = (string)diagnostic?.GetType().GetProperty("Reason")?.GetValue(diagnostic)
                            ?? "the shared Unit HUD capability is unavailable";
                        return retired = true;
                    }
                    hud = answers[0];
                }

                Func<string, ImageSource> images = getImages();
                if (images == null)
                {
                    nextUiAttempt = now + UiRetryTicks;
                    return false;
                }
                SharedTroopHudSession session = SharedTroopHudSession.TrySubscribe(provider, client, out reason);
                if (session != null)
                    categories.TryRegister(provider, hud, images, session, out reason, readExternalMatchers?.Invoke());
            }
            catch (Exception error)
            {
                reason = error.GetBaseException().Message;
            }
            return retired = true;
        }
    }
}
