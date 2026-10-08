using System;
using System.Collections.Generic;
using UnityEngine;

namespace ByzantineIconBearer
{
    // Clone geometry only: keep original texture pixels, UV rectangle, foot pivot,
    // team-mask material and renderer transform. Never mutate shared owner art.
    internal sealed class SpriteScale : IDisposable
    {
        internal const float Factor = 0.95f;
        private readonly Dictionary<Sprite, Sprite> cache = new Dictionary<Sprite, Sprite>();
        private readonly HashSet<Sprite> owned = new HashSet<Sprite>();
        internal Sprite Frame(Sprite original)
        {
            if (original == null || owned.Contains(original)) return original;
            if (cache.TryGetValue(original, out Sprite scaled)) return scaled;
            Rect rect = original.rect;
            if (rect.width <= 0 || rect.height <= 0 || original.pixelsPerUnit <= 0)
                throw new InvalidOperationException("Icon Bearer sprite geometry is invalid.");
            scaled = Sprite.Create(original.texture, rect,
                new Vector2(original.pivot.x / rect.width, original.pivot.y / rect.height),
                original.pixelsPerUnit / Factor, 0, SpriteMeshType.FullRect);
            scaled.name = original.name + "-icon-95pct";
            scaled.hideFlags = HideFlags.HideAndDontSave;
            cache.Add(original, scaled); owned.Add(scaled);
            return scaled;
        }
        public void Dispose()
        {
            foreach (Sprite sprite in owned) if (sprite != null) UnityEngine.Object.Destroy(sprite);
            owned.Clear(); cache.Clear();
        }
    }
}
