using System;
using System.Collections.Generic;
using System.Linq.Expressions;
using System.Reflection;
using ImageSource = Noesis.ImageSource;

namespace ByzantineUnits
{
    // Registers the Units-owned troop groups once on the Unity thread. The optional provider owns
    // the HUD hooks and these process-lifetime category registrations use the ByzantineUnits GUID.
    internal sealed class OwnedTroopHudCategories
    {
        private readonly Func<uint, UnitVariant, bool> isTagged;
        private bool attempted, ready;

        internal OwnedTroopHudCategories(Func<uint, UnitVariant, bool> isTagged)
        {
            this.isTagged = isTagged ?? throw new ArgumentNullException(nameof(isTagged));
        }

        internal bool TryRegister(Assembly provider, object hud, Func<string, ImageSource> approvedIcon,
            out string reason)
        {
            if (attempted) { reason = "The process-lifetime HUD registration was already attempted."; return false; }
            if (provider == null || hud == null)
            { reason = "The optional shared Unit HUD owner is unavailable."; return false; }

            Type capability = provider.GetType("APIShared.IUnitHudPresentationCapability", false);
            Type activation = provider.GetType("APIShared.IUnitHudActivationCapability", false);
            Type snapshot = provider.GetType("APIShared.UnitHudUnitSnapshot", false);
            Type matcher = provider.GetType("APIShared.UnitHudCategoryMatcher", false);
            Type resolver = provider.GetType("APIShared.UnitHudCategoryImageResolver", false);
            Type definition = provider.GetType("APIShared.UnitHudCategoryDefinition", false);
            Type tint = provider.GetType("APIShared.UnitHudTint", false);
            Type surface = provider.GetType("APIShared.UnitHudSurface", false);
            Type diagnostic = provider.GetType("APIShared.NativeCapabilityDiagnostic", false);
            if (capability == null || activation == null || !capability.IsInstanceOfType(hud) ||
                !activation.IsInstanceOfType(hud) || snapshot == null || matcher == null || resolver == null ||
                definition == null || tint == null || surface == null || diagnostic == null)
            { reason = "The shared Unit HUD owner lacks the required category or activation contract."; return false; }

            MethodInfo register = capability.GetMethod("TryRegisterCategory",
                new[] { definition, matcher, diagnostic.MakeByRefType() });
            MethodInfo setActive = activation.GetMethod("SetOwnerActive", new[] { typeof(bool) });
            MethodInfo refresh = capability.GetMethod("RequestRefresh", Type.EmptyTypes);
            ConstructorInfo define = definition.GetConstructor(new[] { typeof(string), typeof(string), typeof(int),
                surface, resolver, tint, typeof(int) });
            if (register?.ReturnType != typeof(bool) || setActive?.ReturnType != typeof(void) ||
                refresh?.ReturnType != typeof(void) || define == null)
            { reason = "The shared Unit HUD category signature differs."; return false; }

            try
            {
                var pending = new List<object[]>();
                object selection = Enum.Parse(surface, "TroopSelection");
                foreach (SelectionKind kind in UnitSelectionKinds.Kinds)
                {
                    if (kind.External) continue;
                    if (!UnitCatalog.TryFind(kind.Key, kind.Loadout, out UnitVariant variant) || variant.Chimp != kind.Carrier)
                        throw new InvalidOperationException("The existing selection kind differs from its unit catalog.");
                    ImageSource image = approvedIcon(kind.ArtKey);
                    if (image == null)
                    { reason = "Approved troop icon unavailable: " + kind.ArtKey; return false; }
                    var icon = new LoadedIcon(image);
                    Delegate imageResolver = Delegate.CreateDelegate(resolver, icon, nameof(LoadedIcon.Get));
                    string categoryId = kind.Loadout == null ? kind.Key : kind.Key + ":" + kind.Loadout;
                    object category = define.Invoke(new object[] { categoryId, kind.Plural, kind.Carrier,
                        selection, imageResolver, null, kind.Index });
                    pending.Add(new[] { category, CreateMatcher(snapshot, matcher, variant), null });
                }

                // Keep the entire proposed set dormant until every registration succeeds.
                attempted = true;
                setActive.Invoke(hud, new object[] { false });
                foreach (object[] args in pending)
                {
                    if ((bool)register.Invoke(hud, args)) continue;
                    reason = (string)diagnostic.GetProperty("Reason")?.GetValue(args[2])
                        ?? "A shared Unit HUD category registration was refused.";
                    return false;
                }
                setActive.Invoke(hud, new object[] { true });
                ready = true;
                refresh.Invoke(hud, null);
                reason = null;
                return true;
            }
            catch (Exception error)
            {
                // Even if an unexpected provider failure leaves an active category, its matcher has no demand.
                ready = false;
                reason = error.GetBaseException().Message;
                return false;
            }
        }

        private Delegate CreateMatcher(Type snapshot, Type matcher, UnitVariant variant)
        {
            // Compiled delegates do no reflection or asset reads on selection.
            var unit = Expression.Parameter(snapshot, "unit");
            var global = Expression.Property(unit, "GlobalId");
            var carrier = Expression.Equal(Expression.Property(unit, "VanillaType"), Expression.Constant(variant.Chimp));
            var valid = Expression.AndAlso(Expression.NotEqual(unit, Expression.Constant(null, snapshot)),
                Expression.AndAlso(Expression.Property(unit, "IsAlive"),
                Expression.AndAlso(carrier, Expression.GreaterThan(Expression.Property(unit, "GameId"), Expression.Constant(0)))));
            Func<uint, UnitVariant, bool> resolveTag = MatchesReadyTag;
            var tagged = Expression.Invoke(Expression.Constant(resolveTag), global, Expression.Constant(variant));
            var marked = Expression.AndAlso(Expression.NotEqual(global, Expression.Constant(0U)), tagged);
            return Expression.Lambda(matcher, Expression.AndAlso(valid, marked), unit).Compile();
        }

        private bool MatchesReadyTag(uint globalId, UnitVariant variant) => ready && isTagged(globalId, variant);

        private sealed class LoadedIcon
        {
            private readonly ImageSource image;
            internal LoadedIcon(ImageSource image) { this.image = image; }
            public ImageSource Get() => image;
        }
    }
}
