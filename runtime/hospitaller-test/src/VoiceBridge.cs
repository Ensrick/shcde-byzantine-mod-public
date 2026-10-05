using MonoMod.RuntimeDetour;
using System;
using System.Reflection;
using UnityEngine;

namespace HospitallerTest
{
    // Compose at the existing managed contract: ByzantinePreview remains the only native speech owner.
    internal sealed class VoiceBridge : IDisposable
    {
        private delegate bool Handles(string file);
        private delegate string Resolve(int unit, string file);
        private delegate AudioClip Load(string token);
        private Hook handlesHook, resolveHook, loadHook;
        private Handles originalHandles;
        private Resolve originalResolve;
        private Load originalLoad;
        private readonly Func<int, string, string> resolve;
        private readonly Func<string, AudioClip> load;
        private bool disposed;
        internal VoiceBridge(Type api, Func<int, string, string> resolve, Func<string, AudioClip> load)
        {
            this.resolve = resolve; this.load = load;
            MethodInfo Method(string name, Type result, params Type[] parameters)
            {
                MethodInfo method = api.GetMethod(name, BindingFlags.Public | BindingFlags.Static, null, parameters, null);
                if (method == null || method.ReturnType != result) throw new MissingMethodException(api.FullName, name);
                return method;
            }
            MethodInfo handles = Method("Handles", typeof(bool), typeof(string));
            MethodInfo resolver = Method("Resolve", typeof(string), typeof(int), typeof(string));
            MethodInfo loader = Method("LoadClip", typeof(AudioClip), typeof(string));
            try
            {
                loadHook = new Hook(loader, (Load)LoadDetour);
                originalLoad = loadHook.GenerateTrampoline<Load>();
                resolveHook = new Hook(resolver, (Resolve)ResolveDetour);
                originalResolve = resolveHook.GenerateTrampoline<Resolve>();
                handlesHook = new Hook(handles, (Handles)HandlesDetour);
                originalHandles = handlesHook.GenerateTrampoline<Handles>();
            }
            catch { Dispose(); throw; }
        }
        private bool HandlesDetour(string file) => originalHandles(file) || (!disposed && VoicePolicy.TryMap(file, out _));
        private string ResolveDetour(int unit, string file)
        {
            string existing = originalResolve(unit, file);
            return existing ?? (disposed ? null : resolve(unit, file));
        }
        private AudioClip LoadDetour(string token) => !disposed && VoicePolicy.FromToken(token) != null ? load(token) : originalLoad(token);
        public void Dispose()
        {
            disposed = true;
            handlesHook?.Dispose(); resolveHook?.Dispose(); loadHook?.Dispose();
        }
    }
}
