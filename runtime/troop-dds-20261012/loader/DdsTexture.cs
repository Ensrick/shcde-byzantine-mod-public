using System;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using ByzantineStartupHash;
using SHCDESE.Extensions;
using UnityEngine;

namespace ByzantineTroopDds
{
    public sealed class DdsStatistics
    {
        public long FileReads, FileBytes, HashAttempts, UploadAttempts, TexturesCreated, UploadedCompressedBytes, Failures;
    }

    public static class DdsTexture
    {
        private static long fileReads, fileBytes, hashAttempts, uploadAttempts, texturesCreated, uploadBytes, failures;
        private static int successNotices, failureNotices;

        // Caller owns the transient bytes. Nothing stores the DDS buffer after the
        // upload/capture transaction; CaptureBytes uses the migrated DDS hash identity.
        public static byte[] ReadVerified(string path, string expectedHash, int width, int height)
        {
            if (!ValidHash(expectedHash)) throw new InvalidDataException("Invalid troop DDS manifest hash.");
            Interlocked.Increment(ref fileReads);
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                byte[] prefix = DdsHeader.ReadPrefix(stream);
                DdsInfo info = DdsHeader.Validate(prefix, stream.Length, Path.GetFileName(path));
                Dimensions(info, width, height);
                if (stream.Length > int.MaxValue) throw new InvalidDataException("Troop DDS is too large.");
                var data = new byte[(int)stream.Length];
                Array.Copy(prefix, data, prefix.Length);
                DdsHeader.ReadExact(stream, data, prefix.Length, data.Length - prefix.Length);
                Interlocked.Add(ref fileBytes, data.Length);
                Interlocked.Increment(ref hashAttempts);
                using (SHA256 sha = FastHash.Create())
                    if (!string.Equals(BitConverter.ToString(sha.ComputeHash(data)).Replace("-", ""),
                        expectedHash, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Troop DDS does not match its manifest hash: " + Path.GetFileName(path));
                return data;
            }
        }

        public static Texture2D Load(string path, string expectedHash, int width, int height, string name)
        { return Upload(ReadVerified(path, expectedHash, width, height), width, height, name); }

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
        // generation or sharing. Installed SE LoadDds uploads the validated blocks as-is.
        // Unity calls remain on the original loader's captured metadata owner thread.
        public static Texture2D Upload(byte[] data, int width, int height, string name)
        {
            Texture2D texture = null;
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
                texture = TextureExtensions.LoadDds(data);
                if (texture == null) throw new InvalidDataException("Installed SE could not upload troop DDS " + name + ".");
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
                if (Interlocked.Increment(ref successNotices) <= 16)
                    Notice("troop-dds|stage=compressed-upload|name=" + name + "|format=" + info.Format +
                        "|width=" + width + "|height=" + height + "|payload_bytes=" + info.PayloadBytes +
                        "|cpu_readable=false|mips=1|pixels_observed=false");
                return texture;
            }
            catch (Exception error)
            {
                if (!ReferenceEquals(texture, null)) UnityEngine.Object.Destroy(texture);
                Interlocked.Increment(ref failures);
                if (Interlocked.Increment(ref failureNotices) <= 16)
                    Notice("troop-dds|stage=compressed-upload|FAILED|name=" + name + "|error=" +
                        error.GetType().Name + "|reason=" + error.Message + "|png_fallback=false");
                throw;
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
        private static void Notice(string message) { try { Console.WriteLine(message); } catch { } }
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
