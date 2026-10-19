using System.Reflection;
using UnityEngine;

namespace ByzantinePreview
{
    /// <summary>
    /// GitHub #2: the map editor draws a troop's placement preview as a pixie (GameMap.processTestMap
    /// records 8/9 -> addUpdatePixie), not on the two cursor renderers. A pixie is a pooled simpleSprite
    /// taken from ObjectPool pool 0 without a row container, so it stays under the pool's used-objects
    /// container ("GeneralPool") when SetBodySprite paints it. Every other pool-0 sprite the game paints
    /// is in a row container or is reparented to its unit or fly first, and the cursors are unparented
    /// (decompiled GameMap, SE 2.14.1). S1 run-20261015-193200 saw the preview only there: the donor's
    /// body sheet at image 1 and no cursor record.
    /// </summary>
    internal static class EditorPixie
    {
        private static readonly FieldInfo usedField = typeof(ObjectPool).GetField("ContainerUsedObjs", BindingFlags.Instance | BindingFlags.NonPublic);
        private static int cacheFrame = -1;
        private static ObjectPool cacheOwner;
        private static Transform generalPool;

        /// <summary>The member this needs, or null when it is bound; a missing member keeps the cursor-only ghost.</summary>
        internal static string Missing => usedField == null ? "ObjectPool.ContainerUsedObjs" : null;

        /// <summary>True for a pixie renderer: its parent is the general pool's used-objects container.</summary>
        internal static bool Is(SpriteRenderer renderer)
        {
            if (renderer == null) return false;
            Transform pool = GeneralPool();
            return pool != null && renderer.transform.parent == pool;
        }

        /// <summary>The general pool's used-objects container, read once per frame and current pool owner.</summary>
        private static Transform GeneralPool()
        {
            ObjectPool pool = ObjectPool.instance;
            if (pool == null)
            {
                cacheFrame = -1;
                cacheOwner = null;
                generalPool = null;
                return null;
            }
            int frame = Time.frameCount;
            if (frame == cacheFrame && object.ReferenceEquals(pool, cacheOwner)) return generalPool;
            cacheFrame = frame;
            cacheOwner = pool;
            generalPool = null;
            if (usedField != null && usedField.GetValue(pool) is GameObject[] used && used.Length > 0 && used[0] != null)
                generalPool = used[0].transform;
            return generalPool;
        }
    }
}
