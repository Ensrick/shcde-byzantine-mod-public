using System;
using System.Reflection;
using CrusaderDE;

namespace ByzantineGoodsIntegration
{
    // Observe the instance the game has published without invoking its lazy getter.
    internal sealed class PublishedViewModel
    {
        private static readonly FieldInfo PublishedInstance = typeof(MainViewModel).GetField("instance",
            BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.DeclaredOnly);
        private readonly FieldInfo publishedInstance;

        internal PublishedViewModel() : this(PublishedInstance) { }
        internal PublishedViewModel(FieldInfo field)
        {
            var type = typeof(MainViewModel);
            if (field == null || field.Name != "instance" || field.DeclaringType != type ||
                !field.IsStatic || !field.IsPrivate || field.FieldType != type)
                throw new InvalidOperationException("MainViewModel observer contract changed: expected declared private static CrusaderDE.MainViewModel.instance.");
            publishedInstance = field;
        }
        internal MainViewModel ReadLoaded()
        {
            if (!MainViewModel.viewModelLoaded) return null;
            return (MainViewModel)publishedInstance.GetValue(null);
        }
    }
}
