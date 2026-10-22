using System;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using ByzantineStartupHash;
using System.Runtime.InteropServices;
using UnityEngine;

namespace ByzantineTroopDds
{
    internal sealed class DdsStatistics
    {
        public long FileReads, FileBytes, HashAttempts, UploadAttempts, TexturesCreated, UploadedCompressedBytes, Failures;
    }

    internal static class DdsTexture
    {
        private static long fileReads, fileBytes, hashAttempts, uploadAttempts, texturesCreated, uploadBytes, failures;

        // Caller owns the transient bytes. Nothing stores the DDS buffer after the
        // upload/capture transaction; CaptureBytes uses the migrated DDS hash identity.
        public static byte[] ReadVerified(string path, string expectedHash, int width, int height)
        {
            byte[] data;
            using (ArtOperation read = ArtEvidence.Begin("read", path))
            {
                try
                {
                    if (!ValidHash(expectedHash)) throw new InvalidDataException("Invalid troop DDS manifest hash.");
                    Interlocked.Increment(ref fileReads);
                    using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
                    {
                        byte[] prefix = DdsHeader.ReadPrefix(stream);
                        DdsInfo info = DdsHeader.Validate(prefix, stream.Length, Path.GetFileName(path));
                        Dimensions(info, width, height);
                        if (stream.Length > int.MaxValue) throw new InvalidDataException("Troop DDS is too large.");
                        data = new byte[(int)stream.Length];
                        Array.Copy(prefix, data, prefix.Length);
                        DdsHeader.ReadExact(stream, data, prefix.Length, data.Length - prefix.Length);
                        Interlocked.Add(ref fileBytes, data.Length);
                    }
                    read.Complete(data.Length);
                }
                catch (Exception error) { read.Fail(error); throw; }
            }
            using (ArtOperation hash = ArtEvidence.Begin("hash", path))
            {
                try
                {
                    Interlocked.Increment(ref hashAttempts);
                    using (SHA256 sha = FastHash.Create())
                        if (!string.Equals(BitConverter.ToString(sha.ComputeHash(data)).Replace("-", ""),
                            expectedHash, StringComparison.OrdinalIgnoreCase))
                            throw new InvalidDataException("Troop DDS does not match its manifest hash: " + Path.GetFileName(path));
                    hash.Complete(data.Length);
                    return data;
                }
                catch (Exception error) { hash.Fail(error); throw; }
            }
        }

        public static Texture2D Load(string path, string expectedHash, int width, int height, string name)
        {
            byte[] verifiedBytes;
            return LoadWithVerifiedBytes(path, expectedHash, width, height, name, out verifiedBytes);
        }

        // Same transaction for callers that also capture the verified upload identity.
        // The caller owns this call-local buffer; the factory does not retain it.
        internal static Texture2D LoadWithVerifiedBytes(string path, string expectedHash, int width, int height, string name, out byte[] verifiedBytes)
        {
            verifiedBytes = null;
            ArtEvidence.ObserveOriginalArtContext();
            using (ArtOperation operation = ArtEvidence.Begin("texture-load", path))
            {
                try
                {
                    verifiedBytes = ReadVerified(path, expectedHash, width, height);
                    Texture2D texture = Upload(verifiedBytes, width, height, name);
                    operation.Complete(); return texture;
                }
                catch (Exception error) { operation.Fail(error); throw; }
            }
        }

        // Cache owners sum their actual colour and mask payloads. This is the single
        // mip's compressed GPU data size, not driver allocation or process memory.
        public static long PayloadBytes(Texture2D texture)
        {
            if (texture == null) throw new ArgumentNullException(nameof(texture));
            if (texture.mipmapCount != 1)
                throw new InvalidDataException("Troop texture payload accounting requires one mip.");
            return DdsHeader.PayloadBytes(texture.format, texture.width, texture.height);
        }

        // This factory performs no alpha multiplication, row flip, decompression, mip
        // generation or sharing. The validated single-mip payload is borrowed only for
        // the public Unity Raw call; no pointer or DDS buffer is retained.
        // Unity calls remain on the original loader's captured metadata owner thread.
        public static Texture2D Upload(byte[] data, int width, int height, string name)
        {
            ArtEvidence.ObserveOriginalArtContext();
            Texture2D texture = null;
            using (ArtOperation operation = ArtEvidence.Begin("upload", name))
            {
            try
            {
                if (string.IsNullOrEmpty(name)) throw new InvalidDataException("Troop DDS texture name is missing.");
                DdsInfo info = DdsHeader.Validate(data, data == null ? 0 : data.LongLength, name);
                Dimensions(info, width, height);
                if (width > SystemInfo.maxTextureSize || height > SystemInfo.maxTextureSize)
                    throw new InvalidDataException("Troop DDS exceeds this graphics card's maximum texture size.");
                if (!SystemInfo.SupportsTextureFormat(info.Format))
                    throw new NotSupportedException("Graphics device cannot upload troop DDS format " + info.Format + ".");
                Interlocked.Increment(ref uploadAttempts);
                using (ArtOperation call = ArtEvidence.Begin("upload_call", name))
                {
                    try
                    {
                        texture = new Texture2D(width, height, info.Format, false, false);
                        GCHandle handle = GCHandle.Alloc(data, GCHandleType.Pinned);
                        try
                        {
                            texture.LoadRawTextureData(IntPtr.Add(handle.AddrOfPinnedObject(), info.HeaderBytes),
                                checked((int)info.PayloadBytes));
                        }
                        finally { handle.Free(); }
                        texture.Apply(false, true);
                        call.Stop(); call.Complete(payloadBytes: info.PayloadBytes);
                    }
                    catch (Exception error) { call.Fail(error); throw; }
                }
                if (texture == null) throw new InvalidDataException("Unity could not upload troop DDS " + name + ".");
                Interlocked.Increment(ref texturesCreated);
                if (texture.width != width || texture.height != height || texture.format != info.Format ||
                    texture.mipmapCount != 1 || texture.isReadable)
                    throw new InvalidDataException("Uploaded troop DDS texture contract changed: " + name);
                texture.name = name;
                texture.filterMode = FilterMode.Point;
                texture.wrapMode = TextureWrapMode.Clamp;
                texture.hideFlags = HideFlags.HideAndDontSave;
                UnityEngine.Object.DontDestroyOnLoad(texture);
                Interlocked.Add(ref uploadBytes, info.PayloadBytes);
                operation.Complete(payloadBytes: info.PayloadBytes);
                return texture;
            }
            catch (Exception error)
            {
                if (!ReferenceEquals(texture, null)) UnityEngine.Object.Destroy(texture);
                Interlocked.Increment(ref failures);
                operation.Fail(error);
                throw;
            }
            }
        }

        private static void Dimensions(DdsInfo info, int width, int height)
        {
            if (info.Width != width || info.Height != height)
                throw new InvalidDataException("Troop DDS dimensions do not match page metadata.");
        }
        private static bool ValidHash(string hash)
        {
            if (hash == null || hash.Length != 64) return false;
            foreach (char value in hash)
                if (!((value >= '0' && value <= '9') || (value >= 'a' && value <= 'f') || (value >= 'A' && value <= 'F')))
                    return false;
            return true;
        }
        public static DdsStatistics GetStatistics()
        {
            return new DdsStatistics {
                FileReads = Interlocked.Read(ref fileReads), FileBytes = Interlocked.Read(ref fileBytes),
                HashAttempts = Interlocked.Read(ref hashAttempts), UploadAttempts = Interlocked.Read(ref uploadAttempts),
                TexturesCreated = Interlocked.Read(ref texturesCreated), UploadedCompressedBytes = Interlocked.Read(ref uploadBytes),
                Failures = Interlocked.Read(ref failures)
            };
        }
    }
}
