using System;
using System.Reflection;

namespace ByzantineSelfTest
{
    /// <summary>Observe only the stock-published instance after its readiness flag.
    /// The lazy Instance getter is never called, even while the constructor has set the flag.</summary>
    internal static class ViewModelReadiness
    {
        private static readonly FieldInfo PublishedInstance = typeof(global::CrusaderDE.MainViewModel).GetField(
            "instance", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.DeclaredOnly);

        internal static global::CrusaderDE.MainViewModel ReadLoaded()
        {
            if (!global::CrusaderDE.MainViewModel.viewModelLoaded) return null;
            var type = typeof(global::CrusaderDE.MainViewModel);
            if (PublishedInstance == null || PublishedInstance.DeclaringType != type ||
                !PublishedInstance.IsStatic || !PublishedInstance.IsPrivate || PublishedInstance.FieldType != type)
                throw new InvalidOperationException("MainViewModel observer contract changed: expected declared private static CrusaderDE.MainViewModel.instance.");
            return (global::CrusaderDE.MainViewModel)PublishedInstance.GetValue(null);
        }
    }
}
