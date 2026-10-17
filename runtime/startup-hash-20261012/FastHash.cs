using System;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

namespace ByzantineStartupHash
{
    // Verified artwork hashing. Only initialization failures may choose the original BCL
    // provider. After any input has reached CNG, failure is terminal for that instance.
    internal static class FastHash
    {
        private static readonly object gate = new object();
        private static bool checkedProvider, available;
        private static string reason;
        private static int notices, successNotices;

        public static SHA256 Create()
        {
            lock (gate)
            {
                if (!checkedProvider)
                {
                    try
                    {
                        using (var sha = new WindowsSha256())
                        {
                            Verify(sha.ComputeHash(new byte[0]), "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
                            Verify(sha.ComputeHash(new byte[] {97,98,99}), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
                        }
                        available = true;
                        checkedProvider = true;
                        SuccessNotice();
                    }
                    catch (Exception error)
                    {
                        if (!InitializationError(error)) throw;
                        reason = error.GetType().Name + ": " + error.Message;
                        checkedProvider = true;
                    }
                }
                if (!available)
                {
                    Notice(reason);
                    return SHA256.Create();
                }
            }
            string failure;
            SHA256 result = Open(() => new WindowsSha256(), out failure);
            if (failure != null) Notice(failure);
            return result;
        }

        // Per-call controlled construction boundary for the offline failure fixture;
        // no mutable global provider or runtime failure switch is exposed.
        internal static SHA256 Open(Func<SHA256> constructor, out string failure)
        {
            try { SHA256 result = constructor(); failure = null; return result; }
            catch (Exception error)
            {
                if (!InitializationError(error)) throw;
                failure = error.GetType().Name + ": " + error.Message;
                return SHA256.Create();
            }
        }

        private static bool InitializationError(Exception error)
        {
            return error is CryptographicException || error is DllNotFoundException ||
                error is EntryPointNotFoundException || error is BadImageFormatException ||
                error is PlatformNotSupportedException;
        }
        private static void Verify(byte[] digest, string expected)
        {
            if (BitConverter.ToString(digest).Replace("-", "").ToLowerInvariant() != expected)
                throw new CryptographicException("Windows SHA256 initialization self-test failed.");
        }
        private static void Notice(string failure)
        {
            lock (gate)
            {
                if (notices++ != 0) return;
                try { Console.WriteLine("startup-hash|provider=original|initialization_fallback=true|reason=" + failure); } catch { }
            }
        }

        private static void SuccessNotice()
        {
            if (successNotices++ != 0) return;
            try { Console.WriteLine("startup-hash|provider=windows-bcrypt|algorithm=sha256|selftest=true|live_startup_verdict=pending"); } catch { }
        }
    }

    internal sealed class WindowsSha256 : SHA256
    {
        private readonly ICngApi api;
        private IntPtr provider, hash;
        private bool disposed;
        private Exception failure;

        public WindowsSha256() : this(new WindowsCng()) { }
        internal WindowsSha256(ICngApi api)
        {
            if (api == null) throw new ArgumentNullException(nameof(api));
            this.api = api;
            HashSizeValue = 256;
            try
            {
                Check(api.Open(out provider), "BCryptOpenAlgorithmProvider");
                uint length, returned;
                Check(api.GetHashLength(provider, out length, out returned), "BCryptGetProperty(HashDigestLength)");
                if (length != 32 || returned != 4) throw new CryptographicException("Windows provider is not SHA256.");
                Initialize();
            }
            catch { Dispose(false); throw; }
        }

        public override void Initialize()
        {
            Guard();
            try
            {
                ReleaseHash(true);
                // NULL/0 lets CNG own its hash object buffer (Windows 7+). No managed
                // array remains pinned across updates, GC or provider lifetime.
                Check(api.Create(provider, out hash), "BCryptCreateHash");
                // HashValue and State are preserved, matching captured SHA256Managed.
                // Mono's TransformFinalBlock performs its own State reset.
            }
            catch (Exception error) { failure = error; throw; }
        }

        protected override void HashCore(byte[] array, int ibStart, int cbSize)
        {
            Guard();
            if (array == null) throw new ArgumentNullException(nameof(array));
            if (ibStart < 0 || cbSize < 0 || ibStart > array.Length - cbSize)
                throw new ArgumentOutOfRangeException(nameof(ibStart));
            if (cbSize == 0) return;
            GCHandle pinned = default(GCHandle);
            try
            {
                pinned = GCHandle.Alloc(array, GCHandleType.Pinned);
                Check(api.Update(hash, IntPtr.Add(pinned.AddrOfPinnedObject(), ibStart), (uint)cbSize), "BCryptHashData");
            }
            catch (Exception error) { failure = error; throw; }
            finally { if (pinned.IsAllocated) pinned.Free(); }
        }

        protected override byte[] HashFinal()
        {
            Guard();
            try
            {
                var digest = new byte[32];
                Check(api.Finish(hash, digest), "BCryptFinishHash");
                return digest;
            }
            catch (Exception error) { failure = error; throw; }
        }

        private void Guard()
        {
            if (disposed) throw new ObjectDisposedException(nameof(WindowsSha256));
            if (failure != null) throw failure;
        }

        protected override void Dispose(bool disposing)
        {
            disposed = true;
            try
            {
                ReleaseHash(disposing);
                // Never close the provider while a failed-to-destroy hash still owns it.
                if (hash == IntPtr.Zero && provider != IntPtr.Zero)
                {
                    int status = api.Close(provider);
                    if (status >= 0) provider = IntPtr.Zero;
                    else if (disposing) Check(status, "BCryptCloseAlgorithmProvider");
                }
            }
            finally { base.Dispose(disposing); }
        }

        private void ReleaseHash(bool throwOnFailure)
        {
            if (hash == IntPtr.Zero) return;
            int status = api.Destroy(hash);
            if (status >= 0) hash = IntPtr.Zero;
            else if (throwOnFailure) Check(status, "BCryptDestroyHash");
        }

        ~WindowsSha256() { try { Dispose(false); } catch { } }
        private static void Check(int status, string operation)
        {
            if (status < 0)
                throw new CryptographicException(operation + " failed: NTSTATUS 0x" + ((uint)status).ToString("x8"));
        }
    }

    // The instance-only native boundary permits deterministic declared failure tests.
    internal interface ICngApi
    {
        int Open(out IntPtr provider);
        int GetHashLength(IntPtr provider, out uint length, out uint returned);
        int Create(IntPtr provider, out IntPtr hash);
        int Update(IntPtr hash, IntPtr input, uint count);
        int Finish(IntPtr hash, byte[] digest);
        int Destroy(IntPtr hash);
        int Close(IntPtr provider);
    }

    internal sealed class WindowsCng : ICngApi
    {
        private readonly string algorithm;
        internal WindowsCng() : this("SHA256") { }
        internal WindowsCng(string algorithm) { this.algorithm = algorithm; }
        public int Open(out IntPtr provider)
        {
            if (Environment.OSVersion.Platform != PlatformID.Win32NT)
                throw new PlatformNotSupportedException("Windows CNG SHA256 requires Windows.");
            return BCryptOpenAlgorithmProvider(out provider, algorithm, null, 0);
        }
        public int GetHashLength(IntPtr provider, out uint length, out uint returned)
        { return BCryptGetProperty(provider, "HashDigestLength", out length, 4, out returned, 0); }
        public int Create(IntPtr provider, out IntPtr hash)
        { return BCryptCreateHash(provider, out hash, IntPtr.Zero, 0, IntPtr.Zero, 0, 0); }
        public int Update(IntPtr hash, IntPtr input, uint count) { return BCryptHashData(hash, input, count, 0); }
        public int Finish(IntPtr hash, byte[] digest) { return BCryptFinishHash(hash, digest, (uint)digest.Length, 0); }
        public int Destroy(IntPtr hash) { return BCryptDestroyHash(hash); }
        public int Close(IntPtr provider) { return BCryptCloseAlgorithmProvider(provider, 0); }

        [DllImport("bcrypt.dll", CharSet=CharSet.Unicode, CallingConvention=CallingConvention.Winapi)]
        private static extern int BCryptOpenAlgorithmProvider(out IntPtr provider, string algorithm, string implementation, uint flags);
        [DllImport("bcrypt.dll", CharSet=CharSet.Unicode, CallingConvention=CallingConvention.Winapi)]
        private static extern int BCryptGetProperty(IntPtr handle, string property, out uint output, uint outputBytes, out uint returned, uint flags);
        [DllImport("bcrypt.dll", CallingConvention=CallingConvention.Winapi)]
        private static extern int BCryptCreateHash(IntPtr provider, out IntPtr hash, IntPtr hashObject, uint hashObjectBytes, IntPtr secret, uint secretBytes, uint flags);
        [DllImport("bcrypt.dll", CallingConvention=CallingConvention.Winapi)]
        private static extern int BCryptHashData(IntPtr hash, IntPtr input, uint count, uint flags);
        [DllImport("bcrypt.dll", CallingConvention=CallingConvention.Winapi)]
        private static extern int BCryptFinishHash(IntPtr hash, [Out] byte[] digest, uint digestBytes, uint flags);
        [DllImport("bcrypt.dll", CallingConvention=CallingConvention.Winapi)]
        private static extern int BCryptDestroyHash(IntPtr hash);
        [DllImport("bcrypt.dll", CallingConvention=CallingConvention.Winapi)]
        private static extern int BCryptCloseAlgorithmProvider(IntPtr provider, uint flags);
    }
}

