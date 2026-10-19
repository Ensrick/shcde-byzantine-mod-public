using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using BepInEx.Bootstrap;
using BepInEx.Configuration;

namespace ByzantineSelfTest
{
    /// <summary>G0 only: a no-draw observer of the installed named public UU always-render callback.</summary>
    internal static unsafe class PresentCallbackProbe
    {
        private static int enabled, inside, fault, callbacks, thread, lastFrame = -1, sequence;
        private static long swapChain, firstTicks, lastTicks;
        private static bool registered;
        internal static string AssemblyPath { get; private set; }
        internal static string AssemblySha256 { get; private set; }

        internal static void Register()
        {
            if (registered) throw new InvalidOperationException("G0 Present observer already registered.");
            var plugin = Chainloader.PluginInfos.Values.SingleOrDefault(p => p.Metadata.Name == "UU-ImGUI API");
            if (plugin?.Instance == null) throw new InvalidOperationException("Loaded UU-ImGUI API plugin unavailable.");
            var type = plugin.Instance.GetType();
            if (type.Assembly.GetName().Name != "universal-unity-imgui-api")
                throw new InvalidOperationException("Unexpected UU-ImGUI API assembly identity.");
            var config = type.GetField("AlwaysRendererEnabled", BindingFlags.Public | BindingFlags.Instance)?.GetValue(plugin.Instance) as ConfigEntry<bool>;
            if (config == null || !config.Value) throw new InvalidOperationException("UU public AlwaysRendererEnabled is unavailable or false; G0 never changes it.");
            var api = type.Assembly.GetType("UUIMGUI.API.ImGUIAPI", throwOnError: true);
            var list = api.GetField("UserAlwaysRenderingCallbacksFnPtrs", BindingFlags.Public | BindingFlags.Static)?.GetValue(null) as List<IntPtr>;
            if (list == null) throw new InvalidOperationException("UU public always-callback contract unavailable.");
            AssemblyPath = plugin.Location;
            AssemblySha256 = Evidence.Sha256File(AssemblyPath);
            if (AssemblySha256 != "d98415528ba84f0dff17f283f72d0003d65eca8f30993e5bafe1d425ba8ce9b7" ||
                new FileInfo(AssemblyPath).Length != 71680)
                throw new InvalidOperationException("UU callback assembly differs from the reviewed installed contract.");
            // Register during Awake, as in the captured startup ordering. No load-order dependency is added.
            list.Add((IntPtr)(void*)(delegate*<ref IntPtr, ref uint, ref uint, void>)&Observe);
            registered = true;
            Volatile.Write(ref enabled, 1);
        }

        // No draws, ref-argument writes, logging, allocation, external callback or lock on the render path.
        private static void Observe(ref IntPtr chain, ref uint syncInterval, ref uint flags)
        {
            if (Volatile.Read(ref enabled) == 0) return;
            if (Interlocked.CompareExchange(ref inside, 1, 0) != 0) { Interlocked.Exchange(ref fault, 1); return; }
            try
            {
                Interlocked.Increment(ref sequence);
                int currentThread = Environment.CurrentManagedThreadId;
                int observedThread = Interlocked.CompareExchange(ref thread, currentThread, 0);
                long currentChain = chain.ToInt64();
                long observedChain = Interlocked.CompareExchange(ref swapChain, currentChain, 0);
                int frame = SelfTestDriver.FrameNumber;
                if (currentChain == 0 || (observedThread != 0 && observedThread != currentThread) ||
                    (observedChain != 0 && observedChain != currentChain) || frame < Volatile.Read(ref lastFrame))
                    Interlocked.Exchange(ref fault, 1);
                if (frame > Volatile.Read(ref lastFrame))
                {
                    long now = LogCapture.Clock.ElapsedTicks;
                    Interlocked.CompareExchange(ref firstTicks, now, 0);
                    Interlocked.Exchange(ref lastTicks, now);
                    Volatile.Write(ref lastFrame, frame);
                    Interlocked.Increment(ref callbacks);
                }
            }
            catch { Interlocked.Exchange(ref fault, 1); }
            finally { Interlocked.Increment(ref sequence); Volatile.Write(ref inside, 0); }
        }

        internal static void Sample(GraphicsStartupProgress progress)
        {
            // A bounded seqlock read: if the callback is active, try again next Unity Update.
            int before = Volatile.Read(ref sequence);
            if ((before & 1) != 0) return;
            int count = Volatile.Read(ref callbacks), hookThread = Volatile.Read(ref thread), frame = Volatile.Read(ref lastFrame);
            long chain = Interlocked.Read(ref swapChain), first = Interlocked.Read(ref firstTicks), last = Interlocked.Read(ref lastTicks);
            bool invalid = Volatile.Read(ref fault) != 0;
            if (before != Volatile.Read(ref sequence)) return;
            if (count > 0 || invalid)
                progress.ObservePresentSnapshot(hookThread, chain, count, frame,
                    first / (double)Stopwatch.Frequency, last / (double)Stopwatch.Frequency, invalid);
        }

        // Public API removal mutates an unsynchronized List while its dispatcher may be iterating.
        // Keep the static pointer valid and no-op until this contained process exits instead.
        internal static void Stop() { Volatile.Write(ref enabled, 0); }
    }
}
