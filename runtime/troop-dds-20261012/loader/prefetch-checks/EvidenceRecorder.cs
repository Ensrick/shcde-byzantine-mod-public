// Test boundary: stands in for loader/ArtEvidence.cs and records every operation with its stage and thread.
using System;
using System.Collections.Generic;
using System.Threading;

namespace ByzantineTroopDds
{
    internal static class ArtEvidence
    {
        internal static readonly List<(string Stage, string Asset, int Thread, string Result)> Rows = new List<(string, string, int, string)>();
        public static ArtOperation Begin(string stage, string asset) => new ArtOperation(stage, asset);
        internal static void ObserveOriginalArtContext() { }
        internal static void Record(string stage, string asset, string result) { lock (Rows) Rows.Add((stage, asset, Thread.CurrentThread.ManagedThreadId, result)); }
    }

    internal sealed class ArtOperation : IDisposable
    {
        private readonly string stage, asset; private bool closed;
        internal ArtOperation(string stage, string asset) { this.stage = stage; this.asset = asset; }
        public void Stop() { }
        public void Complete(long bytes = 0, long payloadBytes = 0) { if (!closed) { closed = true; ArtEvidence.Record(stage, asset, "ok:" + bytes); } }
        public void Fail(Exception error) { if (!closed) { closed = true; ArtEvidence.Record(stage, asset, "fail:" + error.Message); } }
        public void Dispose() { }
    }
}
