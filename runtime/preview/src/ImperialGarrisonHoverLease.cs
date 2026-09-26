using System;

namespace ByzantinePreview
{
    /// <summary>One active hover callback, released exactly once on selection or bridge changes.</summary>
    internal sealed class ImperialGarrisonHoverLease
    {
        private object owner;
        private Action<int, string, bool> callback;
        private int buildingId;
        private string key;

        internal void Enter(object nextOwner, int nextBuildingId, string nextKey,
            Action<int, string, bool> nextCallback)
        {
            if (ReferenceEquals(owner, nextOwner) && buildingId == nextBuildingId &&
                StringComparer.Ordinal.Equals(key, nextKey)) return;
            Release();
            nextCallback(nextBuildingId, nextKey, true);
            owner = nextOwner;
            callback = nextCallback;
            buildingId = nextBuildingId;
            key = nextKey;
        }

        internal void Exit(string leavingKey)
        {
            if (StringComparer.Ordinal.Equals(key, leavingKey)) Release();
        }

        internal void ReleaseIfOwnerChanged(object nextOwner)
        {
            if (key != null && !ReferenceEquals(owner, nextOwner)) Release();
        }

        internal void ReleaseIfSelectionChanged(int selectedBuildingId)
        {
            if (key != null && buildingId != selectedBuildingId) Release();
        }

        internal void Release()
        {
            Action<int, string, bool> prior = callback;
            int priorBuildingId = buildingId;
            string priorKey = key;
            owner = null;
            callback = null;
            buildingId = 0;
            key = null;
            if (prior != null && priorKey != null) prior(priorBuildingId, priorKey, false);
        }
    }
}
