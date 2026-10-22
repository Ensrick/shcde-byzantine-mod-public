using System;
using System.IO;
using System.Reflection;
using System.Threading;
using UnityEngine;

namespace ByzantineTeamHeraldry
{
    // A call-local read -> upload -> capture transaction for our reviewed DDS owners.
    // Callback guards prevent ordinary API misuse; the committed, qualified cohort
    // is the trust boundary, not protection against hostile full-trust reflection.
    public sealed class VerifiedDdsPage : IDisposable
    {
        private byte[] bytes;
        private string identity;
        private Func<byte[], int, int, string, Texture2D> upload;
        private Texture2D texture;
        private readonly int width, height, thread;
        private readonly string name;
        private int state; // 0 verified, 1 uploading, 2 uploaded, 3 consumed/failed/disposed
        public long ByteLength { get; private set; }

        private VerifiedDdsPage(byte[] bytes, string identity, int width, int height, string name,
            Func<byte[], int, int, string, Texture2D> upload)
        {
            this.bytes = bytes; this.identity = identity; this.width = width; this.height = height;
            this.name = name; this.upload = upload;
            thread = Thread.CurrentThread.ManagedThreadId; ByteLength = bytes.LongLength;
        }

        public static VerifiedDdsPage Read(string path, string recipeHash, int width, int height, string name,
            Func<string, string, int, int, byte[]> readVerified,
            Func<byte[], int, int, string, Texture2D> upload)
        {
            Assembly owner = RequireCallback(readVerified, "ReadVerified", typeof(byte[]),
                new[] { typeof(string), typeof(string), typeof(int), typeof(int) });
            if (!ReferenceEquals(owner, RequireCallback(upload, "Upload", typeof(Texture2D),
                new[] { typeof(byte[]), typeof(int), typeof(int), typeof(string) })))
                throw new InvalidOperationException("Verified DDS callbacks must belong to the same owner.");
            // This exact owner method reads a fresh array, checks header, dimensions
            // and complete SHA-256 equality. No caller-supplied digest authorizes minting.
            byte[] data = readVerified(path, recipeHash, width, height);
            // The normalized recipe identity equals the computed digest only AFTER
            // successful ReadVerified; neither that digest nor the array is exposed.
            return new VerifiedDdsPage(data, recipeHash.ToLowerInvariant(), width, height, name, upload);
        }

        private static Assembly RequireCallback(Delegate callback, string name, Type result, Type[] parameters)
        {
            if (callback == null || callback.Target != null || callback.GetInvocationList().Length != 1)
                throw new InvalidOperationException("Verified DDS requires one static owner callback: " + name);
            MethodInfo method = callback.Method;
            Type type = method.DeclaringType;
            Assembly owner = type == null ? null : type.Assembly;
            string ownerName = owner == null ? null : owner.GetName().Name;
            if (ownerName != "ByzantineUnits" && ownerName != "ByzantinePreview" && ownerName != "ByzantineTeamHeraldry")
                throw new InvalidOperationException("Unqualified verified DDS owner.");
            int owners = 0;
            foreach (Assembly loaded in AppDomain.CurrentDomain.GetAssemblies())
                if (loaded.GetName().Name == ownerName) { owners++; if (!ReferenceEquals(loaded, owner)) owners += 2; }
            if (owners != 1 || owner.IsDynamic || !ReferenceEquals(method.Module, owner.ManifestModule) ||
                type.FullName != "ByzantineTroopDds.DdsTexture" || !type.IsAbstract || !type.IsSealed ||
                !ReferenceEquals(owner.GetType(type.FullName, false), type) || method.Name != name ||
                !method.IsPublic || !method.IsStatic || method.IsGenericMethod || method.ContainsGenericParameters ||
                method.ReturnType != result || method.CallingConvention != CallingConventions.Standard ||
                (method.Attributes & MethodAttributes.PinvokeImpl) != 0)
                throw new InvalidOperationException("Verified DDS owner callback changed: " + name);
            ParameterInfo[] actual = method.GetParameters();
            if (actual.Length != parameters.Length) throw new InvalidOperationException("Verified DDS callback arity changed.");
            for (int i = 0; i < actual.Length; i++)
                if (actual[i].ParameterType != parameters[i]) throw new InvalidOperationException("Verified DDS callback signature changed.");
            return owner;
        }

        public Texture2D Upload()
        {
            RequireThread();
            if (Interlocked.CompareExchange(ref state, 1, 0) != 0)
                throw new InvalidOperationException("Verified DDS upload is one-shot.");
            byte[] input = bytes; bytes = null;
            Func<byte[], int, int, string, Texture2D> invoke = upload; upload = null;
            try
            {
                // The selected audited owner borrows this private source only for
                // synchronous public Unity LoadRawTextureData, which sets texture
                // CPU memory. Its local pin ends before Apply, matching SE ordering.
                // Input-only/no-retention behavior is the public API/cohort contract,
                // not an isolation guarantee against arbitrary native corruption.
                texture = invoke(input, width, height, name);
                state = 2;
                return texture;
            }
            catch { identity = null; state = 3; throw; }
            finally { input = null; invoke = null; }
        }

        public Texture2D Capture()
        {
            RequireThread();
            if (Interlocked.CompareExchange(ref state, 3, 2) != 2)
                throw new InvalidOperationException("Verified DDS capture requires its one successful upload.");
            Texture2D bound = texture; texture = null;
            string verifiedIdentity = identity; identity = null;
            // Caller retains texture ownership; the receipt never destroys it.
            return SpriteArtwork.CaptureVerified(bound, verifiedIdentity, ByteLength);
        }

        private void RequireThread()
        {
            if (Thread.CurrentThread.ManagedThreadId != thread)
                throw new InvalidOperationException("Verified DDS transaction changed its owner thread.");
        }

        public void Dispose()
        {
            RequireThread();
            // Do not let reentrant cleanup during the borrowed-buffer callback
            // close the receipt and then be resurrected by its successful return.
            if (state == 1) throw new InvalidOperationException("Verified DDS upload is still in progress.");
            state = 3; bytes = null; identity = null; upload = null; texture = null;
        }
    }
}
