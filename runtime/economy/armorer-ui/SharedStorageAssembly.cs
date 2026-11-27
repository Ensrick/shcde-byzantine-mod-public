using System;
using System.IO;
using System.Reflection;

namespace ByzantineArmorerUI
{
    // Loads the shared-storage satellite (ByzantineArmorerUI.SharedStorage.dll, next to this DLL) by file name
    // and reaches MediumSharedBoot through reflection, so this assembly references no APIShared type at all:
    // AbiCheck and the in-game ABI guard pass on APIShared 0.73.4 or with none installed.
    internal sealed class SharedStorageAssembly
    {
        internal const string FileName = "ByzantineArmorerUI.SharedStorage.dll", BootType = "ByzantineArmorerUI.MediumSharedBoot";
        private const BindingFlags Static = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        private readonly MethodInfo whenReady, start;
        internal readonly string Path, Sha256;
        private SharedStorageAssembly(string path, string sha, MethodInfo whenReady, MethodInfo start)
        { Path = path; Sha256 = sha; this.whenReady = whenReady; this.start = start; }

        // Only after SharedStorageProbe found a capable APIShared (the satellite's references then resolve).
        internal static SharedStorageAssembly TryLoad(string directory, out string detail)
        {
            try
            {
                string path = System.IO.Path.Combine(directory, FileName);
                if (!File.Exists(path)) { detail = "shared-assembly-absent"; return null; }
                string sha = MediumArchive.Sha256(File.ReadAllBytes(path));
                // The satellite must bind to THIS loaded ByzantineArmorerUI, never a second copy from disk.
                Assembly own = typeof(SharedStorageAssembly).Assembly;
                AppDomain.CurrentDomain.AssemblyResolve += (sender, args) =>
                    new AssemblyName(args.Name).Name == own.GetName().Name ? own : null;
                Type boot = Assembly.LoadFrom(path).GetType(BootType, false);
                MethodInfo ready = boot?.GetMethod("WhenReady", Static, null, new[] { typeof(string), typeof(Action<object, bool>) }, null);
                MethodInfo run = boot?.GetMethod("Start", Static, null, new[] { typeof(object), typeof(IMediumSharedHost) }, null);
                // A duplicate ByzantineArmorerUI would make these types differ; refuse rather than mix them.
                if (ready == null || run == null || run.ReturnType != typeof(ISharedMediumStore)) { detail = "shared-assembly-contract-missing"; return null; }
                detail = "shared-assembly-loaded";
                return new SharedStorageAssembly(path, sha, ready, run);
            }
            catch (Exception ex) { detail = "shared-assembly-failed:" + ex.GetType().Name; return null; }
        }

        internal void WhenReady(string owner, Action<object, bool> callback) => Invoke(whenReady, owner, callback);
        internal ISharedMediumStore Start(object client, IMediumSharedHost host) => (ISharedMediumStore)Invoke(start, client, host);

        private static object Invoke(MethodInfo method, params object[] arguments)
        {
            try { return method.Invoke(null, arguments); }
            catch (TargetInvocationException ex) when (ex.InnerException != null)
            { System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(ex.InnerException).Throw(); throw; }
        }
    }
}
