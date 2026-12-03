using APIShared;
using APIShared.Presentation;
using BepInEx.Logging;
using CrusaderDE;
using Noesis;
using SHCDESE.API;
using System;
using System.IO;
using System.Linq.Expressions;
using System.Reflection;
using Expression = System.Linq.Expressions.Expression;
using Path = System.IO.Path;

namespace ByzantineUnits
{
    /// <summary>
    /// Process-rooted opt-in startup. API readiness never implies Unity dispatch:
    /// use the existing shared UI queue/publisher, not Update or another hook.
    /// The early plugin object may be destroyed by SHCDE, so this runtime is
    /// rooted by UnitsPlugin's static field until explicit retirement/restart.
    /// </summary>
    internal sealed class SelectionHudRuntime : IDisposable
    {
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly byte[][] iconBytes;
        private readonly ModApiClient client;
        // Publication/retirement lock; never the simulation lock. API callbacks
        // run outside registry locks. Order: runtime -> category -> API registry.
        private readonly object lifecycle = new object();
        private IUiFrameWorkRegistration frame;
        private IUnitHudPresentationCapability hud;
        private SelectionHudIdentitySource identities;
        private SelectionHudCategories categories;
        private Func<MainViewModel> viewModel;
        private volatile bool disposed;
        private bool allowed;

        internal SelectionHudRuntime(ManualLogSource log, UnitPlacement placement, string unitsDirectory)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            if (unitsDirectory == null) throw new ArgumentNullException(nameof(unitsDirectory));
            // File work is bounded and completed before any frequent callback.
            iconBytes = ReadIcons(unitsDirectory);
            client = ApiShared.ForMod("ByzantineUnits");
            client.WhenReady(_ => {
                if (disposed) return;
                if (!client.Ui.TryPost(Begin)) Warn("Selection HUD Unity dispatch unavailable; native grouping retained.");
            });
        }

        private void Begin()
        {
            lock (lifecycle)
            {
            if (disposed) return;
            try
            {
                if (!client.TryGetUnitHudPresentation(out hud, out NativeCapabilityDiagnostic diagnostic))
                { Warn("Selection HUD shared capability unavailable: " + diagnostic); return; }
                if (!(hud is IUnitHudActivationCapability))
                    throw new InvalidOperationException("Selection HUD requires category activation; no legacy hooks are installed.");
                FieldInfo field = typeof(MainViewModel).GetField("instance", BindingFlags.Static | BindingFlags.NonPublic)
                    ?? throw new MissingFieldException(nameof(MainViewModel), "instance");
                viewModel = Expression.Lambda<Func<MainViewModel>>(Expression.Field(null, field)).Compile();
                identities = new SelectionHudIdentitySource(new SelectionHudNativeContext(placement),
                    SelectionHudPreviewIdentity.Bind(Warn));
                if (!client.Ui.TryRegisterBeforeRender("selection-hud", Frame, out frame, out string reason))
                    throw new InvalidOperationException("Selection HUD frame registration refused: " + reason);
                frame.SetContinuous(true);
            }
            catch (Exception error) { Fault(error); }
            }
        }

        private void Frame()
        {
            lock (lifecycle)
            {
            if (disposed) return;
            try
            {
                if (categories == null)
                {
                    MainViewModel vm = viewModel();
                    if (vm == null) return;
                    // One-time UI-thread materialization from already bounded bytes.
                    // Resolvers used by future HUD refreshes return cached sources only.
                    var images = new ImageSource[iconBytes.Length];
                    for (int i = 0; i < iconBytes.Length; i++)
                    {
                        byte[] bytes = iconBytes[i];
                        if (bytes != null)
                            try { images[i] = vm.LoadImageFile(bytes); }
                            catch (Exception error) { Warn("Selection HUD icon kept Vanilla for " + SelectionBarPolicy.Kinds[i].DisplayName + ": " + error.Message); }
                        iconBytes[i] = null;
                    }
                    allowed = !GameNetworkAPI.IsMultiplayerGame();
                    categories = new SelectionHudCategories(hud, identities, images, allowed, Warn);
                    Warn("Selection HUD categories registered with APIShared; native consumer hooks absent; live GUI acceptance pending.");
                }
                bool current = !GameNetworkAPI.IsMultiplayerGame();
                if (current != allowed) { allowed = current; categories.SetActive(current); }
                if (current && identities.PollRevisionChanged()) hud.RequestRefresh();
            }
            catch (Exception error) { Fault(error); }
            }
        }

        private byte[][] ReadIcons(string unitsDirectory)
        {
            const int maximumBytes = 256 * 1024;
            string assets = Path.Combine(Path.GetDirectoryName(Path.GetFullPath(unitsDirectory)), "assets");
            var result = new byte[SelectionBarPolicy.Kinds.Length][];
            foreach (SelectionKind kind in SelectionBarPolicy.Kinds)
            {
                try
                {
                    if (Path.GetFileName(kind.ArtKey) != kind.ArtKey || kind.ArtKey.IndexOfAny(new[] { '/', '\\' }) >= 0)
                        throw new InvalidDataException("Unsupported icon key.");
                    string path = Path.Combine(assets, "menu_" + kind.ArtKey + ".png");
                    using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
                    {
                        if (stream.Length < 24 || stream.Length > maximumBytes) throw new InvalidDataException("Bounded PNG required.");
                        var bytes = new byte[(int)stream.Length];
                        int offset = 0;
                        while (offset < bytes.Length)
                        {
                            int read = stream.Read(bytes, offset, bytes.Length - offset);
                            if (read == 0) throw new EndOfStreamException();
                            offset += read;
                        }
                        if (bytes[0] != 137 || bytes[1] != 80 || bytes[2] != 78 || bytes[3] != 71 ||
                            bytes[4] != 13 || bytes[5] != 10 || bytes[6] != 26 || bytes[7] != 10 ||
                            bytes[12] != 73 || bytes[13] != 72 || bytes[14] != 68 || bytes[15] != 82 ||
                            PngSize(bytes, 16) < 1 || PngSize(bytes, 16) > 512 || PngSize(bytes, 20) < 1 || PngSize(bytes, 20) > 512)
                            throw new InvalidDataException("PNG signature/dimensions refused.");
                        result[kind.Index] = bytes;
                    }
                }
                catch (Exception error) { Warn("Selection HUD icon unavailable for " + kind.DisplayName + "; Vanilla image retained: " + error.Message); }
            }
            return result;
        }

        private static uint PngSize(byte[] bytes, int offset) =>
            (uint)bytes[offset] << 24 | (uint)bytes[offset + 1] << 16 | (uint)bytes[offset + 2] << 8 | bytes[offset + 3];

        private void Fault(Exception error)
        {
            Dispose();
            Warn("Selection HUD stopped; native grouping retained: " + error);
        }
        private void Warn(string message) { try { log.LogWarning(message); } catch { } }

        public void Dispose()
        {
            lock (lifecycle)
            {
            if (disposed) return;
            disposed = true;
            categories?.Dispose();
            if (frame != null)
            {
                try { frame.SetContinuous(false); } catch (Exception error) { Warn("Selection HUD frame retirement failed: " + error); }
                try { frame.CancelPending(); } catch (Exception error) { Warn("Selection HUD pending retirement failed: " + error); }
            }
            // The API owns its process-lived hooks. Never dispose or replace them.
            }
        }
    }
}
