using System;
using System.Linq.Expressions;
using System.Reflection;

namespace ByzantineUnits
{
    /// <summary>
    /// Keeps the shared owner dormant outside a confirmed local ready session.
    /// Read the publisher's Current instead of trusting queued notification payloads:
    /// an old replay or end can be delivered while another session is already authoritative.
    /// </summary>
    internal sealed class SharedTroopHudSession
    {
        private readonly object sync = new object();
        private readonly Func<bool> isLocalReady;
        private Action<bool> setActive;
        private bool active;

        private SharedTroopHudSession(Func<bool> isLocalReady) => this.isLocalReady = isLocalReady;

        internal static SharedTroopHudSession TrySubscribe(Assembly provider, object client, out string reason)
        {
            Type lifecycle = provider.GetType("APIShared.IMissionLifecycleCapability", true);
            Type notification = provider.GetType("APIShared.MissionLifecycleNotification", true);
            Type diagnostic = provider.GetType("APIShared.NativeCapabilityDiagnostic", true);
            Type callbackType = typeof(Action<>).MakeGenericType(notification);
            MethodInfo getLifecycle = client.GetType().GetMethod("TryGetMissionLifecycle",
                new[] { lifecycle.MakeByRefType(), diagnostic.MakeByRefType() });
            MethodInfo register = lifecycle.GetMethod("TryRegisterObserver",
                new[] { typeof(string), callbackType, callbackType, callbackType, diagnostic.MakeByRefType() });
            PropertyInfo current = lifecycle.GetProperty("Current");
            if (getLifecycle?.ReturnType != typeof(bool) || register?.ReturnType != typeof(bool) || current == null)
            {
                reason = "optional mission lifecycle contract differs";
                return null;
            }

            var answer = new object[2];
            if (!(bool)getLifecycle.Invoke(client, answer) || answer[0] == null)
            {
                reason = (string)diagnostic.GetProperty("Reason")?.GetValue(answer[1])
                    ?? "shared mission lifecycle is unavailable";
                return null;
            }

            object ownerLifecycle = answer[0];
            var context = Expression.Variable(current.PropertyType, "context");
            var mode = Expression.Variable(context.Type.GetProperty("Mode").PropertyType, "mode");
            var readMode = Expression.Block(new[] { mode },
                Expression.Assign(mode, Expression.Property(context, "Mode")),
                Expression.AndAlso(Expression.Not(Expression.Property(mode, "IsRealMultiplayer")),
                    Expression.NotEqual(Expression.Property(mode, "Kind"),
                        Expression.Constant(Enum.Parse(mode.Type.GetProperty("Kind").PropertyType, "Unknown")))));
            var readReady = Expression.Block(new[] { context },
                Expression.Assign(context, Expression.Property(Expression.Constant(ownerLifecycle, lifecycle), current)),
                Expression.AndAlso(Expression.NotEqual(context, Expression.Constant(null, context.Type)), readMode));
            var session = new SharedTroopHudSession(Expression.Lambda<Func<bool>>(readReady).Compile());
            MethodInfo onChange = typeof(SharedTroopHudSession).GetMethod(nameof(OnSessionChanged),
                BindingFlags.Instance | BindingFlags.NonPublic).MakeGenericMethod(notification);
            Delegate callback = Delegate.CreateDelegate(callbackType, session, onChange);
            var arguments = new object[] { "distinct-troop-groups", callback, callback, callback, null };
            if (!(bool)register.Invoke(ownerLifecycle, arguments))
            {
                reason = (string)diagnostic.GetProperty("Reason")?.GetValue(arguments[4])
                    ?? "shared mission lifecycle refused the troop HUD observer";
                return null;
            }
            reason = null;
            return session;
        }

        internal void EnableAfterRegistration(Action<bool> applyActivation)
        {
            lock (sync)
            {
                setActive = applyActivation;
                RefreshActivation();
            }
        }

        private void OnSessionChanged<T>(T _)
        {
            lock (sync) RefreshActivation();
        }

        private void RefreshActivation()
        {
            if (setActive == null) return;
            bool next = isLocalReady();
            if (next == active) return;
            setActive(next);
            active = next;
        }
    }
}
