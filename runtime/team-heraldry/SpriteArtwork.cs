using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using UnityEngine;

namespace ByzantineTeamHeraldry
{
    // Called only by our three committed atlas loaders/body assignments.
    // No native hooks, player-number assumptions, texture-name matching or clock edits.
    public static class SpriteArtwork
    {
        private sealed class Pair
        {
            internal string Path, Hash;
            internal int Width, Height;
            internal Exception Failure;
        }
        private sealed class Frame
        {
            internal Sprite Normal, White;
        }
        private static Dictionary<string, Pair> pairs;
        private static readonly Dictionary<Texture2D, Pair> declared = new Dictionary<Texture2D, Pair>();
        private static readonly Dictionary<Texture2D, Texture2D> whites = new Dictionary<Texture2D, Texture2D>();
        private static readonly Dictionary<Sprite, Frame> frames = new Dictionary<Sprite, Frame>();
        private static readonly string root = System.IO.Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);

        private static string Hash(byte[] bytes)
        {
            using (var sha = SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
        }
        private static void LoadRegistry()
        {
            if (pairs != null) return;
            var found = new Dictionary<string, Pair>(StringComparer.Ordinal);
            string prefix = System.IO.Path.GetFullPath(root) + System.IO.Path.DirectorySeparatorChar;
            foreach (string line in File.ReadAllLines(System.IO.Path.Combine(root, "pairs.tsv")))
            {
                if (line.Length == 0 || line[0] == '#') continue;
                string[] f = line.Split('\t');
                if (f.Length != 5 || f[0].Length != 64 || f[2].Length != 64)
                    throw new InvalidDataException("Invalid heraldry page declaration");
                string path = System.IO.Path.GetFullPath(System.IO.Path.Combine(root, f[1]));
                if (!path.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Heraldry page outside its package");
                var p = new Pair { Path = path, Hash = f[2], Width = int.Parse(f[3]), Height = int.Parse(f[4]) };
                if (p.Width <= 0 || p.Height <= 0) throw new InvalidDataException("Invalid heraldry dimensions");
                Pair previous;
                if (found.TryGetValue(f[0], out previous))
                {
                    if (previous.Hash != p.Hash || previous.Width != p.Width || previous.Height != p.Height)
                        throw new InvalidDataException("Ambiguous heraldry page hash");
                }
                else found.Add(f[0], p);
            }
            if (found.Count == 0) throw new InvalidDataException("Empty heraldry registry");
            pairs = found;
            Console.WriteLine("TeamHeraldry registry: " + found.Count + " declared paired pages; displayed-yellow selector; live verdict pending");
        }
        public static Texture2D CaptureFile(Texture2D texture, string path)
        {
            StandingPreview.SetContext(System.IO.Path.GetDirectoryName(path));
            return CaptureBytes(texture, File.ReadAllBytes(path));
        }
        public static Texture2D CaptureBytes(Texture2D texture, byte[] bytes)
        {
            if (texture == null) throw new ArgumentNullException(nameof(texture));
            LoadRegistry();
            Prune();
            StandingPreview.Capture(texture, bytes);
            Pair p;
            if (pairs.TryGetValue(Hash(bytes), out p))
            {
                if (texture.width != p.Width || texture.height != p.Height)
                    throw new InvalidDataException("Heraldry source page dimensions changed");
                declared[texture] = p;
            }
            return texture;
        }
        public static void Prune()
        {
            StandingPreview.Prune();
            var deadTextures = new List<Texture2D>();
            foreach (var entry in declared) if (entry.Key == null) deadTextures.Add(entry.Key);
            foreach (var normal in deadTextures)
            {
                Texture2D white;
                if (whites.TryGetValue(normal, out white)) UnityEngine.Object.Destroy(white);
                whites.Remove(normal); declared.Remove(normal);
            }
            var deadFrames = new List<Sprite>();
            foreach (var entry in frames)
                if (entry.Value.Normal == null || entry.Value.Normal.texture == null) deadFrames.Add(entry.Key);
            foreach (var key in deadFrames)
            {
                Frame f = frames[key];
                if (f.White != null) UnityEngine.Object.Destroy(f.White);
                frames.Remove(key);
            }
        }
        private static Texture2D White(Texture2D normal, Pair p)
        {
            if (p.Failure != null) throw p.Failure;
            Texture2D texture;
            if (whites.TryGetValue(normal, out texture) && texture != null) return texture;
            texture = null;
            try
            {
                byte[] png = File.ReadAllBytes(p.Path);
                if (Hash(png) != p.Hash) throw new InvalidDataException("Heraldry white page hash changed");
                texture = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                if (!texture.LoadImage(png, true) || texture.width != p.Width || texture.height != p.Height)
                    throw new InvalidDataException("Invalid heraldry white page");
                texture.name = normal.name + "_yellow_artwork";
                texture.filterMode = normal.filterMode;
                texture.wrapMode = normal.wrapMode;
                texture.hideFlags = HideFlags.HideAndDontSave;
                UnityEngine.Object.DontDestroyOnLoad(texture);
                whites[normal] = texture;
                return texture;
            }
            catch (Exception error) { UnityEngine.Object.Destroy(texture); p.Failure = error; throw; }
        }
        // Icon Bearer's existing size adapter must receive its own original
        // scaled sprite on later refreshes, so white clones cannot shrink again.
        public static Sprite Normal(Sprite original)
        {
            if (original == null) return original;
            Frame f;
            return StandingPreview.Normal(frames.TryGetValue(original, out f) ? f.Normal : original);
        }
        public static Sprite Resolve(Color displayed, Sprite original)
        {
            if (original == null) return original;
            Frame f;
            if (frames.TryGetValue(original, out f))
                return TeamArtworkPolicy.IsDisplayedYellow(displayed.r, displayed.g, displayed.b) ? f.White : f.Normal;
            if (!TeamArtworkPolicy.IsDisplayedYellow(displayed.r, displayed.g, displayed.b)) return original;
            Pair p;
            if (!declared.TryGetValue(original.texture, out p)) return original;
            Rect r = original.rect;
            Sprite white = Sprite.Create(White(original.texture, p), r,
                new Vector2(original.pivot.x / r.width, original.pivot.y / r.height),
                original.pixelsPerUnit, 0, SpriteMeshType.FullRect, original.border);
            white.name = original.name;
            white.hideFlags = HideFlags.HideAndDontSave;
            UnityEngine.Object.DontDestroyOnLoad(white);
            f = new Frame { Normal = original, White = white };
            frames.Add(original, f);
            frames.Add(white, f);
            return white;
        }
    }
}
