using APIShared;
using Noesis;
using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>Exact, current identity only. A negative result leaves the unit in Vanilla.</summary>
    internal interface ISelectionHudIdentitySource
    {
        int Classify(UnitHudUnitSnapshot unit);
    }

    /// <summary>
    /// Opt-in #64 consumer of the one shared troop-HUD owner. This class never
    /// installs hooks, renders buttons, registers click handlers, or dispatches commands.
    /// Register once on Unity; registrations remain process-lived. Dispose only
    /// disables this feature's stable category IDs, preserving other owner contributions.
    /// </summary>
    internal sealed class SelectionHudCategories : IDisposable
    {
        private readonly IUnitHudPresentationCapability hud;
        private readonly IUnitHudActivationCapability activation;
        private readonly ISelectionHudIdentitySource identities;
        private readonly Action<string> report;
        private readonly List<Entry> entries = new List<Entry>();
        private readonly object lifecycle = new object();
        private volatile bool active, disposed;

        private sealed class Entry
        {
            internal readonly SelectionHudCategories Owner;
            internal readonly SelectionKind Kind;
            internal readonly ImageSource Image;
            internal readonly string Id;
            internal Entry(SelectionHudCategories owner, SelectionKind kind, ImageSource image)
            {
                Owner = owner; Kind = kind; Image = image;
                Id = "selection:" + kind.Key + (kind.Loadout == null ? string.Empty : ":" + kind.Loadout);
            }
            internal bool Matches(UnitHudUnitSnapshot unit)
            {
                // Check demand before optional engine reads. No allocation, reflection
                // or asset access occurs on this frequent, possibly repeated callback.
                if (!Owner.active || Owner.disposed || unit == null || !unit.IsAlive ||
                    unit.GameId <= 0 || unit.GlobalId == 0 || unit.GlobalId > int.MaxValue ||
                    unit.VanillaType != Kind.Carrier || unit.OwnerPlayerId < 1 || unit.OwnerPlayerId > 8) return false;
                int kind = Owner.identities.Classify(unit);
                return Owner.active && !Owner.disposed && kind == Kind.Index;
            }
            internal ImageSource ResolveImage() => Image;
        }

        internal SelectionHudCategories(IUnitHudPresentationCapability hud,
            ISelectionHudIdentitySource identities, IReadOnlyList<ImageSource> images,
            bool initiallyActive = true, Action<string> report = null)
        {
            this.hud = hud ?? throw new ArgumentNullException(nameof(hud));
            this.identities = identities ?? throw new ArgumentNullException(nameof(identities));
            this.report = report;
            activation = hud as IUnitHudActivationCapability
                ?? throw new InvalidOperationException("Unit HUD category activation is required; native grouping retained.");
            if (images == null || images.Count != SelectionBarPolicy.Kinds.Length)
                throw new ArgumentException("One preloaded image or explicit Vanilla fallback per supported kind is required.", nameof(images));

            try
            {
                foreach (SelectionKind kind in SelectionBarPolicy.Kinds)
                {
                    var entry = new Entry(this, kind, images[kind.Index]);
                    var definition = new UnitHudCategoryDefinition(entry.Id, kind.Plural,
                        kind.Carrier, UnitHudSurface.TroopSelection, entry.ResolveImage,
                        tint: new UnitHudTint(0, 0, 0, 0), order: kind.Index);
                    if (!hud.TryRegisterCategory(definition, entry.Matches, out NativeCapabilityDiagnostic diagnostic))
                        throw new InvalidOperationException("Unit HUD category refused: " + entry.Id + "; " + diagnostic);
                    // Keep the just-registered matcher inert until every category exists.
                    // Only successfully owned registrations enter the rollback set.
                    entries.Add(entry);
                    if (!activation.SetCategoryActive(entry.Id, false))
                        throw new InvalidOperationException("Unit HUD activation refused: " + entry.Id);
                }
                SetActive(initiallyActive);
            }
            catch { Dispose(); throw; }
        }

        internal void SetActive(bool value)
        {
            lock (lifecycle)
            {
            if (disposed) return;
            active = false;
            try
            {
                foreach (Entry entry in entries)
                    if (!activation.SetCategoryActive(entry.Id, value))
                        throw new InvalidOperationException("Owned Unit HUD category disappeared: " + entry.Id);
                active = value;
                hud.RequestRefresh();
            }
            catch { Dispose(); throw; }
            }
        }

        public void Dispose()
        {
            lock (lifecycle)
            {
            if (disposed) return;
            active = false; disposed = true;
            // A partial backend failure must not prevent attempts for the other IDs.
            // Matchers remain false even if logical deactivation itself fails.
            foreach (Entry entry in entries)
                try
                {
                    if (!activation.SetCategoryActive(entry.Id, false) && CleanupFailure == null)
                        CleanupFailure = new InvalidOperationException("Owned Unit HUD cleanup refused: " + entry.Id);
                }
                catch (Exception error) { if (CleanupFailure == null) CleanupFailure = error; }
            try { hud.RequestRefresh(); }
            catch (Exception error) { if (CleanupFailure == null) CleanupFailure = error; }
            if (CleanupFailure != null)
                try { report?.Invoke("Selection HUD logical cleanup incomplete; matchers stay disabled: " + CleanupFailure); } catch { }
            }
        }

        internal Exception CleanupFailure { get; private set; }
    }
}
