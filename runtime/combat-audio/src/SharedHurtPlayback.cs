using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq.Expressions;
using System.Reflection;
using System.Threading;

namespace ByzantineCombatAudio
{
    internal enum SharedHurtMode { Legacy, Shared, Unavailable }

    // The optional provider is bound once during startup. The selected callback
    // uses direct property access and the existing private RNG during playback.
    internal sealed class SharedHurtPlayback
    {
        internal const string ProviderGuid = "APIShared_Serp";
        private const string Owner = "ByzantineCombatAudio";
        private const BindingFlags StaticPublic = BindingFlags.Public | BindingFlags.Static;
        private readonly int percent, melee, projectile, nativeAudited, inGameConfirmed;
        private readonly Func<bool> projectileAllowed;
        private readonly HurtSoundChance meleeChance = new HurtSoundChance();
        private readonly HurtSoundChance projectileChance = new HurtSoundChance();
        private int armed;

        private SharedHurtPlayback(int percent, int melee, int projectile, int nativeAudited, int inGameConfirmed,
            Func<bool> projectileAllowed)
        {
            this.percent = percent;
            this.melee = melee;
            this.projectile = projectile;
            this.nativeAudited = nativeAudited;
            this.inGameConfirmed = inGameConfirmed;
            this.projectileAllowed = projectileAllowed;
        }

        internal static SharedHurtMode Prepare(bool providerKnown, Assembly provider, int percent,
            Func<bool> projectileAllowed, Func<Assembly, Action<Action>> bindReadiness,
            Action<bool, string> completed, out object registration, out string reason)
        {
            registration = null;
            reason = string.Empty;
            if (provider == null)
            {
                if (!providerKnown) return SharedHurtMode.Legacy;
                reason = "The enrolled APIShared plugin instance was unavailable at startup.";
                return SharedHurtMode.Unavailable;
            }

            object[] registerArgs = null;
            MethodInfo setEnabled = null;
            SharedHurtPlayback rule = null;
            try
            {
                Type situations = provider.GetType("APIShared.Audio.SoundSituation", false);
                if (situations == null || !situations.IsEnum ||
                    !Enum.IsDefined(situations, "MeleePain") || !Enum.IsDefined(situations, "ProjectilePain"))
                    return SharedHurtMode.Legacy;

                Type events = AudioType(provider, "SoundEvents");
                object melee = Enum.Parse(situations, "MeleePain");
                object projectile = Enum.Parse(situations, "ProjectilePain");
                PropertyInfo playback = events.GetProperty("PlaybackAvailable", StaticPublic);
                PropertyInfo supported = events.GetProperty("SupportedSituations", StaticPublic);
                if (playback?.PropertyType != typeof(bool) || supported == null || !(bool)playback.GetValue(null))
                {
                    reason = "The shared provider's managed playback hook is unavailable.";
                    return SharedHurtMode.Unavailable;
                }
                Action<Action> whenReady = bindReadiness(provider);

                Type selection = AudioType(provider, "SoundSourceSelection");
                Type pre = AudioType(provider, "SoundPreEventArgs");
                Type post = AudioType(provider, "SoundPostEventArgs");
                Type handle = AudioType(provider, "SoundRegistration");
                Type evidence = AudioType(provider, "SituationEvidence");
                Type callbackType = typeof(Action<>).MakeGenericType(pre);
                MethodInfo tryCreate = selection.GetMethod("TryCreate", StaticPublic, null, new[] {
                        typeof(IEnumerable<string>), typeof(IEnumerable<>).MakeGenericType(situations),
                        selection.MakeByRefType(), typeof(string).MakeByRefType() }, null);
                MethodInfo tryRegister = events.GetMethod("TryRegister", StaticPublic, null, new[] {
                    typeof(string), typeof(string), callbackType, typeof(Action<>).MakeGenericType(post),
                    selection, handle.MakeByRefType(), typeof(string).MakeByRefType(), typeof(int) }, null);
                setEnabled = handle.GetMethod("SetEnabled", new[] { typeof(bool) });
                PropertyInfo enabled = handle.GetProperty("Enabled");
                if (tryCreate?.ReturnType != typeof(bool) || tryRegister?.ReturnType != typeof(bool) ||
                    setEnabled?.ReturnType != typeof(void) || enabled?.PropertyType != typeof(bool))
                    throw new MissingMemberException("The APIShared pain registration contract changed.");

                var values = Array.CreateInstance(situations, 2);
                values.SetValue(melee, 0);
                values.SetValue(projectile, 1);
                object[] createArgs = { null, values, null, null };
                if (!(bool)tryCreate.Invoke(null, createArgs) || !selection.IsInstanceOfType(createArgs[2]))
                    throw new InvalidOperationException("Could not select both pain situations: " + createArgs[3]);

                rule = new SharedHurtPlayback(percent, Convert.ToInt32(melee), Convert.ToInt32(projectile),
                    Convert.ToInt32(Enum.Parse(evidence, "NativeAudited")), Convert.ToInt32(Enum.Parse(evidence, "InGameConfirmed")),
                    projectileAllowed);
                Delegate callback = rule.CompileCallback(pre, callbackType, situations, evidence);
                // Until the exact handle is validated, a callback retained by a
                // failed or reentrant registration cannot change presentation.
                registerArgs = new object[] { Owner, "SharedPainPlayback", callback, null, createArgs[2], null, null, 0 };
                if (!(bool)tryRegister.Invoke(null, registerArgs) || !handle.IsInstanceOfType(registerArgs[5]) ||
                    !(bool)enabled.GetValue(registerArgs[5]))
                    throw new InvalidOperationException("Could not register the shared pain policy: " + registerArgs[6]);

                var pending = registerArgs[5];
                setEnabled.Invoke(pending, new object[] { false });
                // Registration happens on the consumer's Unity startup thread.
                // The provider's terminal callback may run on its loader thread,
                // where the handle's documented atomic activation is safe.
                whenReady(() => rule.Complete(pending, setEnabled, playback, supported, melee, projectile, completed));
                registration = pending;
                return SharedHurtMode.Shared;
            }
            catch (Exception error)
            {
                // The callback remains inert even when a failing provider does
                // not return a handle. Disable a returned partial handle too.
                if (rule != null) Volatile.Write(ref rule.armed, 0);
                if (registerArgs != null && registerArgs[5] != null)
                {
                    try { setEnabled?.Invoke(registerArgs[5], new object[] { false }); }
                    catch (Exception) { }
                }
                reason = error.GetBaseException().Message;
                return SharedHurtMode.Unavailable;
            }
        }

        private static Type AudioType(Assembly assembly, string name) =>
            assembly.GetType("APIShared.Audio." + name, true);

        internal static Action<Action> BindReadiness(Assembly provider)
        {
            Type api = provider.GetType("APIShared.IApiShared", true);
            Type callback = typeof(Action<>).MakeGenericType(api);
            MethodInfo whenReady = provider.GetType("APIShared.ApiShared", true).GetMethod("WhenReady", StaticPublic,
                null, new[] { callback }, null);
            if (whenReady?.ReturnType != typeof(void))
                throw new MissingMethodException("The APIShared terminal readiness contract changed.");
            return action => {
                var unused = Expression.Parameter(api, "api");
                var wrapped = Expression.Lambda(callback, Expression.Invoke(Expression.Constant(action)), unused).Compile();
                whenReady.Invoke(null, new object[] { wrapped });
            };
        }

        private void Complete(object handle, MethodInfo setEnabled, PropertyInfo playback, PropertyInfo supported,
            object melee, object projectile, Action<bool, string> completed)
        {
            try
            {
                if (!(bool)playback.GetValue(null) || !HasBothSituations(supported.GetValue(null) as IEnumerable, melee, projectile))
                {
                    completed(false, "The provider did not verify both native pain situations and Unity playback.");
                    return;
                }
                setEnabled.Invoke(handle, new object[] { true });
                Volatile.Write(ref armed, 1);
            }
            catch (Exception error)
            {
                completed(false, error.GetBaseException().Message);
                return;
            }
            completed(true, string.Empty);
        }

        private static bool HasBothSituations(IEnumerable supported, object melee, object projectile)
        {
            if (supported == null) return false;
            bool hasMelee = false, hasProjectile = false;
            foreach (object value in supported)
            {
                hasMelee |= Equals(value, melee);
                hasProjectile |= Equals(value, projectile);
            }
            return hasMelee && hasProjectile;
        }

        private Delegate CompileCallback(Type pre, Type callback, Type situations, Type evidence)
        {
            var arg = Expression.Parameter(pre, "args");
            var context = Expression.Property(arg, "Context");
            var local = Expression.Variable(context.Type, "context");
            var situation = Expression.Property(local, "Situation");
            var proof = Expression.Property(local, "SituationEvidence");
            var veto = Expression.Property(arg, "SkipOriginalFunction");
            MethodInfo setVeto = ((PropertyInfo)veto.Member).GetSetMethod();
            if (situation.Type != situations || proof.Type != evidence || veto.Type != typeof(bool) || setVeto == null)
                throw new MissingMemberException("The APIShared pain playback fields changed.");
            MethodInfo decide = typeof(SharedHurtPlayback).GetMethod(nameof(Suppress),
                BindingFlags.Instance | BindingFlags.NonPublic);
            return Expression.Lambda(callback,
                Expression.Block(new[] { local },
                    Expression.Assign(local, context),
                    Expression.IfThen(Expression.AndAlso(Expression.Not(veto),
                        Expression.Call(Expression.Constant(this), decide,
                            Expression.Convert(situation, typeof(int)), Expression.Convert(proof, typeof(int)))),
                        Expression.Call(arg, setVeto, Expression.Constant(true)))), arg).Compile();
        }

        private bool Suppress(int situation, int evidence)
        {
            if (Volatile.Read(ref armed) == 0 || (evidence != nativeAudited && evidence != inGameConfirmed)) return false;
            if (situation == melee) return !meleeChance.Keep(percent);
            return situation == projectile && projectileAllowed() && !projectileChance.Keep(percent);
        }
    }
}
