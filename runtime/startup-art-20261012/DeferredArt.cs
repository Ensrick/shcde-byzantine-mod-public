using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using UnityEngine;
using ByzantineTroopDds;
#if UNIT_LOADER
using FrameArt = ByzantineUnits.FrameArt;
#else
using FrameArt = ByzantinePreview.FrameArt;
#endif

namespace ByzantineStartupArt
{
    // A PageSpec instance denotes one original loader page, never a content cache key.
    public sealed class PageSpec
    {
        public string ColourPath, MaskPath, ColourHash, MaskHash, Label, Context;
        public int Width, Height;
        public Shader Shader;
    }

    public sealed class FrameSpec
    {
        public string Name;
        public int X, Y, Width, Height;
        public float PivotX, PivotY, PixelsPerUnit;
    }

    // RGBA byte totals are width*height*4 per colour and mask, not measured GPU,
    // driver, process-private or working-set memory. Unity may allocate differently.
    // DDS owner counter contract dds_owner_invocation_return_v1: legacy DecodeAttempts
    // counts Upload invocations; legacy TextureAllocations counts validated Upload returns.
    // Neither counts allocations hidden inside a throwing SE factory or PNG decodes.
    public sealed class ArtStatistics
    {
        public long MetadataPages, MetadataFrames, TheoreticalAllPageRgbaBytes;
        public long FileReads, DecodeAttempts, TextureAllocations, MaterialAllocations, SpriteAllocations;
        public long PagesRealized, SpritesRealized, ResidentPages, ResidentSprites, ResidentRgbaBytes, Failures;
        /// <summary>PERF-02b: paints that kept the native frame while a first-use page realized; pump steps taken.</summary>
        public long FirstUseDeferred, FirstUseSteps;
    }

    /// <summary>
    /// Stable original FrameArt wrappers hold metadata until a renderer needs them. This source
    /// is merged into each original provider assembly; no Unity work runs on a worker thread.
    /// Successful unit art retains its original process lifetime. ReleaseFrames is called only
    /// by the existing explicit Hoplite owner and never creates an owner or an eviction policy.
    /// </summary>
    internal static class DeferredArt
    {
        private sealed class Page
        {
            internal string ColourPath, MaskPath, ColourHash, MaskHash, Label, Context;
            internal int Width, Height, OwnerThread, ActiveFrames;
            internal Shader Shader;
            internal Texture2D Colour, Mask;
            internal Material[] Materials, OwnedMaterials;
            internal Exception Failure, ThreadFailure;
            internal bool Ready, Released;
            internal readonly List<Frame> Frames = new List<Frame>();
            // PERF-02b: colour uploaded by a first-use step, waiting for its mask; queue membership; first deferred frame.
            internal Texture2D PendingColour;
            internal bool Queued;
            internal bool Promoted; // Units 0.1.77.8 / Preview 0.1.18.8: its files were moved to the front of the read queue
            // Units 0.1.77.10 / Preview 0.1.18.12 (Codex editor-ghost-pump-source-1): the frame an editor-only PrefetchFrame
            // queued this page; the pump skips it on that frame. A draw or an urgent request clears it.
            internal int EditorPrefetchFrame = -1;
            internal int WaitSince = -1;
        }

        private sealed class Frame
        {
            internal Page Page;
            internal string Name;
            internal int X, Y, Width, Height;
            internal float PivotX, PivotY, PixelsPerUnit;
            internal Sprite Sprite;
            internal Exception Failure;
            internal bool Released;
        }

        private static readonly object gate = new object();
        private static readonly Dictionary<PageSpec, Page> pages = new Dictionary<PageSpec, Page>();
        private static readonly Dictionary<FrameArt, Frame> frames = new Dictionary<FrameArt, Frame>();
        private static readonly ArtStatistics totals = new ArtStatistics();
        // PERF-02b (Units 0.1.77.3 / Preview 0.1.18.4): pages realizing over frames. Producers (Prefetch, any thread) add
        // under pumpGate only; every step runs on the Unity thread under gate. FirstUseEnabled false = 0.1.77.2 behaviour.
        public static bool FirstUseEnabled = true;
        private static readonly object pumpGate = new object();
        private static readonly List<Page> pumpQueue = new List<Page>();
        private static int pumpCount;
        // PERF-02 (Units 0.1.77.1 / Preview 0.1.18.2): pages by loader directory and page number, for prefetching the
        // pages a unit is about to draw. Its own lock, never held during Unity work, so any thread may prefetch.
        private static readonly object indexGate = new object();
        private static readonly Dictionary<string, Dictionary<int, Page>> byContext =
            new Dictionary<string, Dictionary<int, Page>>(StringComparer.OrdinalIgnoreCase);

        private static int PageNumber(string label)
        {
            int at = label == null ? -1 : label.LastIndexOf("_page", StringComparison.Ordinal);
            return at >= 0 && int.TryParse(label.Substring(at + 5), out int n) && n >= 0 ? n : -1;
        }

        /// <summary>The loader directory of a frame's page (Unity thread, after load); null for a foreign frame.</summary>
        public static string ContextOf(FrameArt frame)
        {
            lock (gate)
                return !ReferenceEquals(frame, null) && frames.TryGetValue(frame, out Frame descriptor) ? descriptor.Page.Context : null;
        }

        /// <summary>
        /// Queue background read-and-verify of these page numbers of one loader directory, colour and mask, unless the
        /// page is already realized, released or failed. Any thread: takes only the index lock and the store's lock.
        /// Returns how many files were requested. Realization, upload and every check stay where they were.
        /// </summary>
        public static int Prefetch(string context, int[] pageNumbers)
        {
            if (string.IsNullOrEmpty(context) || pageNumbers == null) return 0;
            var wanted = new List<Page>(pageNumbers.Length);
            lock (indexGate)
            {
                if (!byContext.TryGetValue(context, out Dictionary<int, Page> numbered)) return 0;
                foreach (int number in pageNumbers)
                    if (numbered.TryGetValue(number, out Page page)) wanted.Add(page);
            }
            int requested = 0;
            var queue = new List<Page>(wanted.Count);
            foreach (Page page in wanted)
            {
                if (Volatile.Read(ref page.Ready) || Volatile.Read(ref page.Released) || Volatile.Read(ref page.Failure) != null) continue;
                DdsTexture.Prefetch(page.ColourPath, page.ColourHash, page.Width, page.Height);
                DdsTexture.Prefetch(page.MaskPath, page.MaskHash, page.Width, page.Height);
                requested += 2;
                queue.Add(page);
            }
            // PERF-02b: realize them over the next frames, before their first draw. PERF-02e: ahead of older queued pages
            // (in their own order), since the unit just armed or tagged draws soonest; ghost pages stay behind.
            if (FirstUseEnabled && queue.Count > 0) EnqueueFirst(queue);
            return requested;
        }

        /// <summary>
        /// Units 0.1.77.8 / Preview 0.1.18.8, any thread: read this frame's page files once on a low-priority background
        /// thread and discard the bytes, so the operating system has them cached before they are first needed (e.g. every
        /// editor ghost page when map-editor mode opens). Nothing is verified, kept or realized here; the normal
        /// read-and-verify path still runs later. False for a realized, released, failed or foreign frame.
        /// </summary>
        public static bool WarmFrameFiles(FrameArt frame)
        {
            if (ReferenceEquals(frame, null)) return false;
            Page page;
            lock (gate)
            {
                if (!frames.TryGetValue(frame, out Frame descriptor)) return false;
                page = descriptor.Page;
                if (page.Ready || page.Released || page.Failure != null) return false;
            }
            return Warm(new[] { page.ColourPath, page.MaskPath }) > 0;
        }

        /// <summary>Units 0.1.77.8 / Preview 0.1.18.8, any thread: WarmFrameFiles for these page numbers of one loader directory.</summary>
        public static int WarmFiles(string context, int[] pageNumbers)
        {
            if (string.IsNullOrEmpty(context) || pageNumbers == null) return 0;
            var paths = new List<string>(pageNumbers.Length * 2);
            lock (indexGate)
            {
                if (!byContext.TryGetValue(context, out Dictionary<int, Page> numbered)) return 0;
                foreach (int number in pageNumbers)
                    if (numbered.TryGetValue(number, out Page page) && !Volatile.Read(ref page.Ready) &&
                        !Volatile.Read(ref page.Released) && Volatile.Read(ref page.Failure) == null)
                    { paths.Add(page.ColourPath); paths.Add(page.MaskPath); }
            }
            return Warm(paths);
        }

        private static readonly object warmGate = new object();
        private static readonly Queue<string> warmQueue = new Queue<string>();
        private static readonly HashSet<string> warmSeen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        private static Thread warmThread;
        private static long warmFiles, warmBytes, warmFailures, warmTicks;

        /// <summary>Files read by the warm thread, their bytes, failures and its reading time (ms).</summary>
        public static void WarmStatistics(out long files, out long bytes, out long failures, out double ms)
        {
            files = Interlocked.Read(ref warmFiles); bytes = Interlocked.Read(ref warmBytes);
            failures = Interlocked.Read(ref warmFailures); ms = Interlocked.Read(ref warmTicks) * 1000.0 / Stopwatch.Frequency;
        }

        // Each path once per session, in request order, one file at a time; the thread waits when nothing is queued.
        private static int Warm(IEnumerable<string> paths)
        {
            int added = 0;
            lock (warmGate)
            {
                foreach (string path in paths)
                    if (!string.IsNullOrEmpty(path) && warmSeen.Add(path)) { warmQueue.Enqueue(path); added++; }
                if (added == 0) return 0;
                if (warmThread == null)
                {
                    warmThread = new Thread(WarmWork) { IsBackground = true, Name = "Byzantine page warm" };
                    try { warmThread.Priority = System.Threading.ThreadPriority.Lowest; } catch (Exception) { }
                    warmThread.Start();
                }
                Monitor.PulseAll(warmGate);
            }
            return added;
        }

        private static void WarmWork()
        {
            byte[] buffer = new byte[1 << 20];
            for (;;)
            {
                string path;
                lock (warmGate)
                {
                    while (warmQueue.Count == 0) Monitor.Wait(warmGate);
                    path = warmQueue.Dequeue();
                }
                long started = Stopwatch.GetTimestamp();
                try
                {
                    DdsTexture.ApplyReadDelay();
                    using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 4096, FileOptions.SequentialScan))
                    {
                        int read;
                        while ((read = stream.Read(buffer, 0, buffer.Length)) > 0) Interlocked.Add(ref warmBytes, read);
                    }
                    Interlocked.Increment(ref warmFiles);
                }
                catch (Exception) { Interlocked.Increment(ref warmFailures); }
                Interlocked.Add(ref warmTicks, Stopwatch.GetTimestamp() - started);
            }
        }

        /// <summary>
        /// PERF-02d, Unity thread: queue the page of this one frame for realization over the next frames (its files on the
        /// prefetch workers, then one upload per frame), e.g. every editor ghost frame when the editor's unit tab opens, so
        /// the ghost and the placement preview never wait for it. Nothing happens for a realized, failed or foreign frame.
        /// </summary>
        public static bool PrefetchFrame(FrameArt frame)
        {
            if (!FirstUseEnabled || ReferenceEquals(frame, null)) return false;
            Page page;
            lock (gate)
            {
                if (!frames.TryGetValue(frame, out Frame descriptor)) return false;
                page = descriptor.Page;
                if (page.Ready || page.Released || page.Failure != null) return false;
            }
            DdsTexture.Prefetch(page.ColourPath, page.ColourHash, page.Width, page.Height);
            DdsTexture.Prefetch(page.MaskPath, page.MaskHash, page.Width, page.Height);
            Enqueue(page, false, Time.frameCount);
            return true;
        }

        private static void Enqueue(Page page, bool urgent, int editorPrefetchFrame = -1)
        {
            lock (pumpGate)
            {
                if (page.Queued)
                {
                    if (urgent)
                    {
                        Volatile.Write(ref page.EditorPrefetchFrame, -1);
                        if (pumpQueue.Count > 1 && !ReferenceEquals(pumpQueue[0], page)) { pumpQueue.Remove(page); pumpQueue.Insert(0, page); }
                    }
                    return;
                }
                Volatile.Write(ref page.EditorPrefetchFrame, editorPrefetchFrame);
                page.Queued = true;
                if (urgent) pumpQueue.Insert(0, page); else pumpQueue.Add(page);
                Volatile.Write(ref pumpCount, pumpQueue.Count);
            }
        }

        private static void EnqueueFirst(List<Page> batch)
        {
            lock (pumpGate)
            {
                for (int i = batch.Count - 1; i >= 0; i--)
                {
                    Page page = batch[i];
                    if (page.Queued) pumpQueue.Remove(page);
                    Volatile.Write(ref page.EditorPrefetchFrame, -1);
                    page.Queued = true;
                    pumpQueue.Insert(0, page);
                }
                Volatile.Write(ref pumpCount, pumpQueue.Count);
            }
        }

        private static void Dequeue(Page page)
        {
            lock (pumpGate)
            {
                if (!page.Queued) return;
                page.Queued = false;
                pumpQueue.Remove(page);
                Volatile.Write(ref pumpCount, pumpQueue.Count);
            }
        }

        /// <summary>
        /// PERF-02b, Unity thread: true when the frame's page is realized, or when the frame is foreign, failed or released
        /// (the caller's normal path then handles it exactly as before). Otherwise the page is queued first, advanced within
        /// this frame's one first-use upload, and false tells the caller to keep the native frame for this paint. A page
        /// that waited FirstUseBudget.MaxWaitFrames is realized synchronously here, as before.
        /// </summary>
        public static bool TryReady(FrameArt frame)
        {
            if (!FirstUseEnabled || ReferenceEquals(frame, null)) return true;
            lock (gate)
            {
                Frame descriptor;
                if (!frames.TryGetValue(frame, out descriptor)) return true;
                Page page = descriptor.Page;
                if (page.Ready || page.Failure != null || page.Released || descriptor.Failure != null || descriptor.Released) return true;
                if (Thread.CurrentThread.ManagedThreadId != page.OwnerThread) return true;
                int now = Time.frameCount;
                if (page.WaitSince < 0) page.WaitSince = now;
                Enqueue(page, true);
                try { Advance(page, now, descriptor.Name, true); }
                catch (Exception) { return true; } // recorded on the page; the caller's normal path reports it once
                if (page.Ready) return true;
                totals.FirstUseDeferred++;
                return false;
            }
        }

        /// <summary>PERF-02b, Unity thread, once per frame from the plugin's driver: one step for the first queued page that can move.</summary>
        public static void Pump()
        {
            if (!FirstUseEnabled || Volatile.Read(ref pumpCount) == 0) return;
            Page[] queued;
            lock (pumpGate) queued = pumpQueue.ToArray();
            lock (gate)
            {
                int now = Time.frameCount;
                foreach (Page page in queued)
                {
                    if (Thread.CurrentThread.ManagedThreadId != page.OwnerThread) continue;
                    if (Volatile.Read(ref page.EditorPrefetchFrame) == now) continue;
                    try { if (Advance(page, now, page.Label, false)) return; }
                    catch (Exception) { } // FailPage recorded it; draws keep the native frame as for any failed page
                }
            }
        }

        // Caller holds gate on the page's owner thread. True when this frame's first-use upload was used or the page finished.
        private static bool Advance(Page page, int now, string name, bool urgent)
        {
            if (page.Ready || page.Released || page.Failure != null) { Dequeue(page); return false; }
            int colourState = page.PendingColour != null ? FirstUseBudget.Ready :
                DdsTexture.PrefetchState(page.ColourPath, page.ColourHash, page.Width, page.Height);
            int maskState = DdsTexture.PrefetchState(page.MaskPath, page.MaskHash, page.Width, page.Height);
            if (colourState == FirstUseBudget.Absent)
            {
                DdsTexture.Prefetch(page.ColourPath, page.ColourHash, page.Width, page.Height, urgent);
                colourState = DdsTexture.PrefetchState(page.ColourPath, page.ColourHash, page.Width, page.Height);
            }
            if (maskState == FirstUseBudget.Absent)
            {
                DdsTexture.Prefetch(page.MaskPath, page.MaskHash, page.Width, page.Height, urgent);
                maskState = DdsTexture.PrefetchState(page.MaskPath, page.MaskHash, page.Width, page.Height);
            }
            int waited = page.WaitSince < 0 ? 0 : now - page.WaitSince;
            if (waited > FirstUseBudget.MaxWaitFrames && !page.Promoted)
            {
                page.Promoted = true;
                // Units 0.1.77.8 / Preview 0.1.18.8: still waiting; its files move to the front of the read queue.
                DdsTexture.Prefetch(page.ColourPath, page.ColourHash, page.Width, page.Height, true);
                DdsTexture.Prefetch(page.MaskPath, page.MaskHash, page.Width, page.Height, true);
            }
            FirstUseBudget.Step step = FirstUseBudget.Decide(false, page.PendingColour != null, colourState, maskState,
                FirstUseBudget.IsAvailable(now), waited);
            if (step == FirstUseBudget.Step.Wait) return false;
            totals.FirstUseSteps++;
            ArtOperation operation = ArtScopeGuard.BeginOriginalContext("first-use-step", name);
            Texture2D mask = null;
            try
            {
                switch (step)
                {
                    case FirstUseBudget.Step.UploadColour:
                        FirstUseBudget.Consume(now);
                        page.PendingColour = LoadTexture(page, page.ColourPath, page.ColourHash, page.Label);
                        break;
                    case FirstUseBudget.Step.UploadMask:
                        FirstUseBudget.Consume(now);
                        mask = LoadTexture(page, page.MaskPath, page.MaskHash, page.Label + "_m");
                        Publish(page, page.PendingColour, mask, name);
                        page.PendingColour = null; mask = null;
                        ReadyNotice(page, 0);
                        Dequeue(page);
                        break;
                    case FirstUseBudget.Step.Synchronous:
                        Realize(page, name);
                        Dequeue(page);
                        break;
                }
                ArtScopeGuard.Complete(operation, 0, 0);
                return true;
            }
            catch (Exception error)
            {
                Destroy(mask);
                if (!page.Ready) { Destroy(page.PendingColour); page.PendingColour = null; }
                Dequeue(page);
                if (page.Failure == null) FailPage(page, error, step.ToString());
                ArtScopeGuard.Fail(operation, error);
                throw page.Failure;
            }
            finally { ArtScopeGuard.Dispose(operation); }
        }

        // Caller holds gate. Seven chop materials over the uploaded pair, then the page is published as ready (no sprite yet).
        private static void Publish(Page page, Texture2D colour, Texture2D mask, string name)
        {
            Material[] materials = new Material[7];
            try
            {
                for (int level = 0; level < materials.Length; level++)
                {
                    Material material = null;
                    ArtOperation creation = ArtScopeGuard.BeginOriginalContext("material-create", name);
                    try
                    {
                        material = new Material(page.Shader);
                        materials[level] = material;
                        totals.MaterialAllocations++;
                        ArtScopeGuard.Complete(creation, 0, 0);
                    }
                    catch (Exception error) { ArtScopeGuard.Fail(creation, error); throw; }
                    finally { ArtScopeGuard.Dispose(creation); }
                    material.name = page.Label + "_chop" + level;
                    material.SetTexture("_TeamMask", mask);
                    material.SetFloat("_SpriteCutoff", level == 0 ? 0f : (level + 4f) / 20f);
                    ArtOperation keep = ArtScopeGuard.Begin("keep", name);
                    try { Keep(material); ArtScopeGuard.Complete(keep, 0, 0); }
                    catch (Exception error) { ArtScopeGuard.Fail(keep, error); throw; }
                    finally { ArtScopeGuard.Dispose(keep); }
                }
            }
            catch
            {
                foreach (Material material in materials) Destroy(material);
                throw;
            }
            page.Colour = colour; page.Mask = mask; page.Materials = materials; page.OwnedMaterials = (Material[])materials.Clone();
            page.Ready = true; page.WaitSince = -1;
            totals.PagesRealized++; totals.ResidentPages++;
            totals.ResidentRgbaBytes += (long)page.Width * page.Height * 8;
        }

        // Caller holds gate: the synchronous realization (as before PERF-02b), reusing a colour a first-use step uploaded.
        private static void Realize(Page page, string name)
        {
            var timer = Stopwatch.StartNew();
            Texture2D colour = page.PendingColour, mask = null;
            if (page.Width > SystemInfo.maxTextureSize || page.Height > SystemInfo.maxTextureSize)
                throw new InvalidDataException("Art page exceeds this graphics card's maximum texture size.");
            if (FirstUseEnabled) FirstUseBudget.Consume(Time.frameCount);
            try
            {
                if (colour == null)
                {
                    DdsTexture.Prefetch(page.MaskPath, page.MaskHash, page.Width, page.Height, urgent: true);
                    colour = LoadTexture(page, page.ColourPath, page.ColourHash, page.Label);
                }
                mask = LoadTexture(page, page.MaskPath, page.MaskHash, page.Label + "_m");
                Publish(page, colour, mask, name);
                page.PendingColour = null;
                ReadyNotice(page, timer.ElapsedMilliseconds);
            }
            catch
            {
                Destroy(mask);
                if (!ReferenceEquals(colour, page.PendingColour)) Destroy(colour);
                throw;
            }
        }

        public static FrameArt Create(PageSpec page, FrameSpec frame)
        {
            if (page == null) throw new ArgumentNullException(nameof(page));
            if (frame == null) throw new ArgumentNullException(nameof(frame));
            lock (gate)
            {
                Page owner;
                if (!pages.TryGetValue(page, out owner))
                {
                    ValidatePage(page);
                    owner = new Page {
                        ColourPath = page.ColourPath, MaskPath = page.MaskPath,
                        ColourHash = page.ColourHash, MaskHash = page.MaskHash,
                        Width = page.Width, Height = page.Height, Shader = page.Shader,
                        Label = page.Label, Context = page.Context,
                        OwnerThread = Thread.CurrentThread.ManagedThreadId
                    };
                    pages.Add(page, owner);
                    int number = PageNumber(owner.Label);
                    if (number >= 0 && !string.IsNullOrEmpty(owner.Context))
                        lock (indexGate)
                        {
                            if (!byContext.TryGetValue(owner.Context, out Dictionary<int, Page> numbered))
                                byContext.Add(owner.Context, numbered = new Dictionary<int, Page>());
                            numbered[number] = owner;
                        }
                    totals.MetadataPages++;
                    totals.TheoreticalAllPageRgbaBytes += (long)owner.Width * owner.Height * 8;
                }
                CheckThread(owner);
                if (owner.Released) throw new ObjectDisposedException(nameof(PageSpec));
                ValidateFrame(owner, frame);
                var descriptor = new Frame {
                    Page = owner, Name = frame.Name, X = frame.X, Y = frame.Y,
                    Width = frame.Width, Height = frame.Height, PivotX = frame.PivotX,
                    PivotY = frame.PivotY, PixelsPerUnit = frame.PixelsPerUnit
                };
                var wrapper = new FrameArt(null, null);
                frames.Add(wrapper, descriptor);
                owner.Frames.Add(descriptor);
                owner.ActiveFrames++;
                totals.MetadataFrames++;
                return wrapper;
            }
        }

        public static bool IsDeferred(FrameArt frame)
        {
            if (ReferenceEquals(frame, null)) return false;
            lock (gate) return frames.ContainsKey(frame);
        }

        // A production hook can skip a terminal failure before any renderer mutation or
        // repeated outer catch/log. This predicate does not touch native Unity objects.
        public static bool IsUsable(FrameArt frame)
        {
            if (ReferenceEquals(frame, null)) return true;
            lock (gate)
            {
                Frame descriptor;
                return !frames.TryGetValue(frame, out descriptor) ||
                    (Thread.CurrentThread.ManagedThreadId == descriptor.Page.OwnerThread &&
                     !descriptor.Released && descriptor.Failure == null &&
                     !descriptor.Page.Released && descriptor.Page.Failure == null);
            }
        }

        public static Sprite GetSprite(FrameArt frame, Sprite existing)
        {
            lock (gate)
            {
                Frame descriptor;
                if (ReferenceEquals(frame, null) || !frames.TryGetValue(frame, out descriptor)) return existing;
                EnsureFrame(descriptor);
                return descriptor.Sprite;
            }
        }

        public static Material[] GetMaterials(FrameArt frame, Material[] existing)
        {
            lock (gate)
            {
                Frame descriptor;
                if (ReferenceEquals(frame, null) || !frames.TryGetValue(frame, out descriptor)) return existing;
                EnsureFrame(descriptor);
                return descriptor.Page.Materials;
            }
        }

        private static void EnsureFrame(Frame frame)
        {
            Page page = frame.Page;
            CheckThread(page);
            if (page.Failure != null) throw page.Failure;
            if (frame.Failure != null) throw frame.Failure;
            if (frame.Released || page.Released) throw new ObjectDisposedException(frame.Name);
            if (page.Ready)
            {
                if (!PageAlive(page))
                {
                    FailPage(page, new InvalidOperationException("Realized art page lost a Unity resource."), "resource-lifetime");
                    throw page.Failure;
                }
                if (!ReferenceEquals(frame.Sprite, null))
                {
                    if (frame.Sprite != null) return;
                    FailFrame(frame, new InvalidOperationException("Realized art frame lost its Unity sprite."));
                    throw frame.Failure;
                }
                Sprite sprite = null;
                ArtOperation realization = ArtScopeGuard.BeginOriginalContext("realization", frame.Name);
                try
                {
                    sprite = MakeSprite(frame, page.Colour);
                    frame.Sprite = sprite;
                    totals.SpritesRealized++;
                    totals.ResidentSprites++;
                    ArtScopeGuard.Complete(realization, 0, 0);
                    return;
                }
                catch (Exception error)
                {
                    Destroy(sprite);
                    FailFrame(frame, error);
                    ArtScopeGuard.Fail(realization, error);
                    throw frame.Failure;
                }
                finally { ArtScopeGuard.Dispose(realization); }
            }

            // PERF-02b: the synchronous path (unchanged steps, now shared with the first-use pump), then the sprite below.
            ArtOperation realizationPage = ArtScopeGuard.BeginOriginalContext("realization", frame.Name);
            try
            {
                Realize(page, frame.Name);
                Dequeue(page);
                ArtScopeGuard.Complete(realizationPage, 0, 0);
            }
            catch (Exception error)
            {
                Destroy(page.PendingColour); page.PendingColour = null;
                Dequeue(page);
                FailPage(page, error, "realization");
                ArtScopeGuard.Fail(realizationPage, error);
                throw page.Failure;
            }
            finally { ArtScopeGuard.Dispose(realizationPage); }
            EnsureFrame(frame); // page is ready: create this frame's sprite
        }

        private static Texture2D LoadTexture(Page page, string path, string hash, string name)
        {
            totals.FileReads++;
            using (var verified = ByzantineTeamHeraldry.VerifiedDdsPage.Read(path, hash, page.Width, page.Height, name,
                DdsTexture.ReadVerified, DdsTexture.Upload))
            {
            Texture2D texture = null;
            try
            {
                // A DDS wrapper invocation, including refusal before the SE factory call.
                totals.DecodeAttempts++;
                texture = verified.Upload();
                // Validated texture returned to this owner; later caller failure still counts.
                totals.TextureAllocations++;
                ArtOperation keep = ArtScopeGuard.Begin("keep", name);
                try { Keep(texture); ArtScopeGuard.Complete(keep, 0, 0); }
                catch (Exception error) { ArtScopeGuard.Fail(keep, error); throw; }
                finally { ArtScopeGuard.Dispose(keep); }
                // Preserve this page's original folder identity before its transient-byte capture.
                ArtOperation context = ArtScopeGuard.Begin("context", path);
                try
                {
                    ByzantineTeamHeraldry.StandingPreview.SetContext(Path.GetDirectoryName(path));
                    ArtScopeGuard.Complete(context, 0, 0);
                }
                catch (Exception error) { ArtScopeGuard.Fail(context, error); throw; }
                finally { ArtScopeGuard.Dispose(context); }
                ArtOperation capture = ArtScopeGuard.Begin("capture", path);
                try
                {
                    verified.Capture();
                    ArtScopeGuard.Complete(capture, verified.ByteLength, 0);
                }
                catch (Exception error) { ArtScopeGuard.Fail(capture, error); throw; }
                finally { ArtScopeGuard.Dispose(capture); }
                return texture;
            }
            catch { Destroy(texture); throw; }
            }
        }

        private static Sprite MakeSprite(Frame frame, Texture2D colour)
        {
            Sprite sprite = null;
            try
            {
                ArtOperation creation = ArtScopeGuard.BeginOriginalContext("sprite-create", frame.Name);
                try
                {
                    sprite = Sprite.Create(colour, new Rect(frame.X, frame.Y, frame.Width, frame.Height),
                        new Vector2(frame.PivotX, frame.PivotY), frame.PixelsPerUnit, 0, SpriteMeshType.FullRect);
                    if (sprite == null) throw new InvalidOperationException("Unity could not create " + frame.Name);
                    totals.SpriteAllocations++;
                    ArtScopeGuard.Complete(creation, 0, 0);
                }
                catch (Exception error) { ArtScopeGuard.Fail(creation, error); throw; }
                finally { ArtScopeGuard.Dispose(creation); }
                sprite.name = frame.Name;
                ArtOperation keep = ArtScopeGuard.Begin("keep", frame.Name);
                try { Keep(sprite); ArtScopeGuard.Complete(keep, 0, 0); }
                catch (Exception error) { ArtScopeGuard.Fail(keep, error); throw; }
                finally { ArtScopeGuard.Dispose(keep); }
                return sprite;
            }
            catch { Destroy(sprite); throw; }
        }

        public static void ReleaseFrames(IEnumerable<FrameArt> ownedFrames)
        {
            if (ownedFrames == null) return;
            lock (gate)
            {
                // Enumerate and check all threads before destroying anything. Duplicate
                // wrapper aliases do not count as extra owners or force native getters.
                var release = new HashSet<Frame>();
                foreach (FrameArt wrapper in ownedFrames)
                {
                    Frame frame;
                    if (!ReferenceEquals(wrapper, null) && frames.TryGetValue(wrapper, out frame) && !frame.Released)
                    { CheckThread(frame.Page); release.Add(frame); }
                }
                foreach (Frame frame in release)
                {
                    frame.Released = true;
                    if (frame.Failure == null) frame.Failure = new ObjectDisposedException(frame.Name);
                    if (!ReferenceEquals(frame.Sprite, null))
                    { Destroy(frame.Sprite); frame.Sprite = null; totals.ResidentSprites--; }
                    if (--frame.Page.ActiveFrames == 0)
                    { DisposePage(frame.Page); frame.Page.Released = true; }
                }
                // Keep lightweight managed tombstones: a surviving array alias cannot
                // realize disposed art again or silently return the wrapper's null fields.
            }
        }

        private static void DisposePage(Page page)
        {
            Dequeue(page);
            if (!ReferenceEquals(page.PendingColour, null)) { Destroy(page.PendingColour); page.PendingColour = null; }
            if (!page.Ready) return;
            foreach (Frame frame in page.Frames)
                if (!ReferenceEquals(frame.Sprite, null))
                { Destroy(frame.Sprite); frame.Sprite = null; totals.ResidentSprites--; }
            foreach (Material material in page.OwnedMaterials) Destroy(material);
            Destroy(page.Mask); Destroy(page.Colour);
            page.Materials = null; page.OwnedMaterials = null; page.Mask = null; page.Colour = null; page.Ready = false;
            totals.ResidentPages--;
            totals.ResidentRgbaBytes -= (long)page.Width * page.Height * 8;
        }

        private static bool PageAlive(Page page)
        {
            if (page.Colour == null || page.Mask == null || page.Materials == null || page.Materials.Length != 7 ||
                page.OwnedMaterials == null || page.OwnedMaterials.Length != 7) return false;
            for (int level = 0; level < page.Materials.Length; level++)
                if (!ReferenceEquals(page.Materials[level], page.OwnedMaterials[level]) || page.OwnedMaterials[level] == null) return false;
            return true;
        }

        private static void FailPage(Page page, Exception error, string stage)
        {
            if (page.Failure != null) return;
            page.Failure = error;
            DisposePage(page);
            totals.Failures++;
            FailureNotice(page.Label, stage, error);
        }

        private static void FailFrame(Frame frame, Exception error)
        {
            if (frame.Failure != null) return;
            frame.Failure = error;
            if (!ReferenceEquals(frame.Sprite, null))
            { Destroy(frame.Sprite); frame.Sprite = null; totals.ResidentSprites--; }
            totals.Failures++;
            FailureNotice(frame.Name, "sprite", error);
        }

        private static void CheckThread(Page page)
        {
            if (Thread.CurrentThread.ManagedThreadId == page.OwnerThread) return;
            if (page.ThreadFailure == null)
                page.ThreadFailure = new InvalidOperationException("Deferred Unity art must run on its metadata owner thread.");
            throw page.ThreadFailure;
        }

        private static void ValidatePage(PageSpec page)
        {
            if (page.Width <= 0 || page.Height <= 0 || ReferenceEquals(page.Shader, null) ||
                string.IsNullOrEmpty(page.ColourPath) || string.IsNullOrEmpty(page.MaskPath) ||
                string.IsNullOrEmpty(page.Label) || !ValidHash(page.ColourHash) || !ValidHash(page.MaskHash))
                throw new InvalidDataException("Invalid deferred art page metadata.");
        }

        private static bool ValidHash(string hash)
        {
            if (hash == null || hash.Length != 64) return false;
            foreach (char c in hash)
                if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F'))) return false;
            return true;
        }

        private static bool Finite(float value) { return !float.IsNaN(value) && !float.IsInfinity(value); }
        private static void ValidateFrame(Page page, FrameSpec frame)
        {
            if (string.IsNullOrEmpty(frame.Name) || frame.X < 0 || frame.Y < 0 || frame.Width <= 0 || frame.Height <= 0 ||
                (long)frame.X + frame.Width > page.Width || (long)frame.Y + frame.Height > page.Height ||
                !Finite(frame.PivotX) || !Finite(frame.PivotY) || !Finite(frame.PixelsPerUnit) || frame.PixelsPerUnit <= 0)
                throw new InvalidDataException("Invalid deferred art frame metadata.");
        }

        private static void Keep(UnityEngine.Object asset)
        { asset.hideFlags = HideFlags.HideAndDontSave; UnityEngine.Object.DontDestroyOnLoad(asset); }
        private static void Destroy(UnityEngine.Object asset)
        { if (!ReferenceEquals(asset, null)) UnityEngine.Object.Destroy(asset); }

        private static void ReadyNotice(Page page, long elapsed)
        {
            ArtScopeGuard.Summary("page-published/" + page.Label + "/" + page.Context);
        }

        private static void FailureNotice(string label, string stage, Exception error)
        {
            ArtOperation operation = ArtScopeGuard.Begin("failure-notice/" + stage, label);
            try { ArtScopeGuard.Fail(operation, error); }
            finally { ArtScopeGuard.Dispose(operation); }
        }


        public static ArtStatistics GetStatistics()
        {
            lock (gate) return new ArtStatistics {
                MetadataPages = totals.MetadataPages, MetadataFrames = totals.MetadataFrames,
                TheoreticalAllPageRgbaBytes = totals.TheoreticalAllPageRgbaBytes,
                FileReads = totals.FileReads, DecodeAttempts = totals.DecodeAttempts,
                TextureAllocations = totals.TextureAllocations, MaterialAllocations = totals.MaterialAllocations,
                SpriteAllocations = totals.SpriteAllocations, PagesRealized = totals.PagesRealized,
                SpritesRealized = totals.SpritesRealized, ResidentPages = totals.ResidentPages,
                ResidentSprites = totals.ResidentSprites, ResidentRgbaBytes = totals.ResidentRgbaBytes,
                Failures = totals.Failures
            };
        }
    }
}
