namespace ByzantineSelfTest
{
    /// <summary>Observe the published view model only after the stock readiness flag.
    /// Instance is a lazy constructor; polling must not create it before HUD initialization.</summary>
    internal static class ViewModelReadiness
    {
        internal static global::CrusaderDE.MainViewModel ReadLoaded()
        {
            if (!global::CrusaderDE.MainViewModel.viewModelLoaded) return null;
            return global::CrusaderDE.MainViewModel.Instance;
        }
    }
}
