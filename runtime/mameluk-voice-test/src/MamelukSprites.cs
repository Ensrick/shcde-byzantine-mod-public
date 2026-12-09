using R3;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace MamelukVoiceTest
{
    internal sealed class MamelukSprites : IDisposable
    {
        internal delegate uint Identity(int slot, out int speed, out bool selected, out int owner, out MamelukLoadout loadout);
        private sealed class Binding
        {
            internal Sprite Lower, Upper, Assigned, AssignedUpper;
            internal string Action, LowerAction;
            internal Material Material, UpperMaterial;
            internal Color Colour, UpperColour;
            internal bool UpperWasVisible;
            internal uint Global;
            internal bool Idle, Attentive, Releasing;
            internal int IdleStart, ReleaseStart, LastTick;
        }

        private readonly Identity identity;
        private readonly Action<string, string> evidence;
        private readonly SpriteBank bank;
        private readonly Dictionary<Chimp, Binding> bindings = new Dictionary<Chimp, Binding>();
        private readonly HashSet<Chimp> pending = new HashSet<Chimp>();
        private readonly HashSet<Sprite> visibleUpperSprites = new HashSet<Sprite>();
        private readonly HashSet<string> observed = new HashSet<string>();
        private readonly HashSet<string> confirmedFrame = new HashSet<string>();
        private readonly IDisposable interpolate, remove;
        private bool failed;

        internal MamelukSprites(string art, Identity identity, Action<string, string> evidence)
        {
            this.identity = identity;
            this.evidence = evidence;
            bank = new SpriteBank(art);
            // The extender's interpolation notification runs before the game's assignments.
            // Queue the visual and paint after ordinary Update, so the native paint cannot undo ours.
            interpolate = UnitR3EventHooks.OnUnitUnityVisualInterpolate.Observable.Subscribe(args =>
            {
                Chimp unit = args?.Chimp;
                if (!failed && unit != null && (unit.file1 == 199 || bindings.ContainsKey(unit))) pending.Add(unit);
            });
            remove = UnitR3EventHooks.OnUnitUnityVisualRemove.Observable.Subscribe(args =>
            {
                Chimp unit = args?.Chimp;
                if (unit == null) return;
                pending.Remove(unit);
                Restore(unit);
            });
            Camera.onPostRender += OnPostRender;
        }

        internal bool Available => !failed;

        internal void Flush()
        {
            if (pending.Count == 0) return;
            foreach (Chimp chimp in pending) Paint(chimp);
            pending.Clear();
            if (bank.HasExcessCorrections)
            {
                visibleUpperSprites.Clear();
                foreach (var binding in bindings.Values)
                    if (binding.AssignedUpper != null) visibleUpperSprites.Add(binding.AssignedUpper);
                bank.TrimShifted(visibleUpperSprites);
            }
        }

        private void OnPostRender(Camera camera)
        {
            if (failed || confirmedFrame.Count >= 32) return;
            foreach (var entry in bindings)
            {
                Chimp chimp = entry.Key;
                Binding binding = entry.Value;
                if (chimp != null && chimp.sprRenderer != null && chimp.sprRenderer.isVisible &&
                    ReferenceEquals(chimp.sprRenderer.sprite, binding.Assigned) &&
                    (binding.AssignedUpper == null || (chimp.sprRenderer2 != null && chimp.sprRenderer2.isVisible &&
                        ReferenceEquals(chimp.sprRenderer2.sprite, binding.AssignedUpper))) &&
                    confirmedFrame.Add(binding.Global + "/" + binding.Action))
                    evidence("observed-outcome", $"key=Mameluk global={binding.Global} slot={chimp.objectID} " +
                        $"action={binding.Action} camera_assignment=true renderer_visible=true");
                if (confirmedFrame.Count >= 32) return;
            }
        }

        private void Paint(Chimp chimp)
        {
            if (failed || chimp == null || chimp.sprRenderer == null) return;
            try
            {
                if (chimp.file1 != 199 || chimp.sprRenderer2 == null)
                { Restore(chimp); return; }
                uint global = identity(chimp.objectID, out int speed, out bool selected, out int owner, out MamelukLoadout loadout);
                if (global == 0 || owner < 0 || owner > 8) { Restore(chimp); return; }
                string armour = bank.Armour(loadout.Lamellar);
                if (bindings.TryGetValue(chimp, out var binding) && binding.Global != global)
                { Restore(chimp); binding = null; }
                binding = binding ?? new Binding { Global = global };
                int tick = SHCDESE.API.GameTimeManagerAPI.Instance.GetElapsedMapTicks();
                bool idle = chimp.image1 >= 1201 && chimp.image1 <= 1456;
                if (idle && (!binding.Idle || binding.Attentive != selected || tick < binding.LastTick)) binding.IdleStart = tick;
                binding.Idle = idle;
                binding.Attentive = selected;
                int idlePhase = idle ? Math.Max(0, tick - binding.IdleStart) % 144 * 32 / 144 : -1;
                // Native non-shooting states may omit the upper layer entirely.
                int nativeUpper = chimp.file2 == 194 ? chimp.image2 : 0;
                bool releasing = SpriteRoute.InReleaseSlot(chimp.image1, nativeUpper);
                if (releasing && (!binding.Releasing || tick < binding.LastTick)) binding.ReleaseStart = tick;
                binding.Releasing = releasing;
                binding.LastTick = tick;
                int releaseAge = releasing ? tick - binding.ReleaseStart : 2;
                var frame = SpriteRoute.Resolve(chimp.image1, nativeUpper, chimp.altFrame1Set, speed == 0,
                    loadout.Lance, selected, idlePhase, releaseAge);
                if (frame.Action == null) { Restore(chimp); return; }

                string action = armour + frame.Action;
                string lowerAction = frame.LowerAction == null ? null : armour + frame.LowerAction;
                Func<string, bool> keep = track => track == action || track == lowerAction || IsInUse(track);
                Sprite upperSprite = null;
                Material upperMaterial = null;
                Sprite sprite;
                Material material;
                if (lowerAction != null)
                {
                    var gait = new SpriteRoute.Frame(null, frame.LowerPhase, 32, frame.Facing);
                    sprite = bank.Get(lowerAction, gait, keep, Vector2.zero, out material, out Vector2 liveSeat);
                    Vector2 fixedSeat = bank.Seat(action, frame);
                    upperSprite = bank.Get(action, frame, keep, liveSeat - fixedSeat, out upperMaterial, out _);
                }
                else sprite = bank.Get(action, frame, keep, Vector2.zero, out material, out _);
                SpriteRenderer lower = chimp.sprRenderer, upper = chimp.sprRenderer2;
                if (!bindings.ContainsKey(chimp)) bindings.Add(chimp, binding);
                if (lower.sprite != binding.Assigned)
                {
                    binding.Lower = lower.sprite;
                    binding.Colour = lower.color;
                    binding.Material = lower.sharedMaterial;
                }
                if (upper.sprite != null && upper.sprite != binding.AssignedUpper)
                {
                    binding.Upper = upper.sprite;
                    binding.UpperMaterial = upper.sharedMaterial;
                    binding.UpperColour = upper.color;
                    binding.UpperWasVisible = upper.enabled;
                }

                // The horse's native colour is its coat. Both private layers use the current player palette.
                int palette = SpriteMapping.remapColours[owner];
                spriteLoader.instance.GetGMMaterial((global::Enums.GM)194, palette, chimp.chopFeet, out Color tint, chimp.transparency);
                lower.sharedMaterial = material;
                lower.color = tint;
                binding.Action = action;
                binding.LowerAction = lowerAction;
                binding.Assigned = lower.sprite = sprite;
                binding.AssignedUpper = upper.sprite = upperSprite;
                if (upperSprite != null)
                {
                    upper.enabled = lower.enabled;
                    upper.sharedMaterial = upperMaterial;
                    upper.color = tint;
                }
                if (observed.Count < 64 && observed.Add(global + "/" + action))
                    evidence("move", $"key=Mameluk global={global} slot={chimp.objectID} action={action} phase={frame.Phase} facing={frame.Facing} assigned={ReferenceEquals(lower.sprite, sprite)} gait={frame.LowerPhase}");
            }
            catch (Exception error)
            {
                failed = true;
                foreach (Chimp unit in new List<Chimp>(bindings.Keys)) Restore(unit);
                evidence("fault", "key=Mameluk art_disabled=" + error.GetType().Name + " detail=" + error.Message);
            }
        }

        private bool IsInUse(string action)
        {
            foreach (var binding in bindings.Values)
                if (binding.Action == action || binding.LowerAction == action) return true;
            return false;
        }

        private void Restore(Chimp chimp)
        {
            if (chimp == null || !bindings.TryGetValue(chimp, out var binding)) return;
            bindings.Remove(chimp);
            if (chimp.sprRenderer != null && chimp.sprRenderer.sprite == binding.Assigned)
            {
                chimp.sprRenderer.sprite = binding.Lower;
                chimp.sprRenderer.sharedMaterial = binding.Material;
                chimp.sprRenderer.color = binding.Colour;
            }
            if (chimp.sprRenderer2 != null && chimp.sprRenderer2.sprite == binding.AssignedUpper)
            {
                chimp.sprRenderer2.sprite = binding.Upper;
                chimp.sprRenderer2.sharedMaterial = binding.UpperMaterial;
                chimp.sprRenderer2.color = binding.UpperColour;
                chimp.sprRenderer2.enabled = binding.UpperWasVisible;
            }
        }

        public void Dispose()
        {
            interpolate.Dispose();
            remove.Dispose();
            Camera.onPostRender -= OnPostRender;
            pending.Clear();
            foreach (Chimp unit in new List<Chimp>(bindings.Keys)) Restore(unit);
            bank.Dispose();
        }
    }

    // The export publishes only complete eight-facing tracks. Files are lower-left
    // atlas coordinates, normalized world-ground pivot, 64 pixels per Unity unit.
    internal sealed class SpriteBank : IDisposable
    {
        private readonly string root;
        private readonly Dictionary<string, Track> tracks = new Dictionary<string, Track>(StringComparer.Ordinal);
        private const long ByteBudget = 256L * 1024 * 1024;
        private long bytes;
        private readonly bool lamellar;

        private sealed class Track
        {
            internal int Phases;
            internal long Bytes, LastUse;
            internal Row[] Rows;
            internal Sprite[] Sprites;
            internal readonly List<UnityEngine.Object> Owned = new List<UnityEngine.Object>();
            internal readonly Dictionary<int, Tuple<Texture2D, Material>> Pages = new Dictionary<int, Tuple<Texture2D, Material>>();
            internal readonly Dictionary<(int Frame, int X, int Y), Sprite> Shifted = new Dictionary<(int, int, int), Sprite>();
        }
        private long useClock;
        internal bool HasExcessCorrections { get; private set; }

        private sealed class Row
        {
            internal int Page;
            internal Rect Rect;
            internal Vector2 Pivot;
            internal Vector2 Seat;
        }

        internal SpriteBank(string root)
        {
            this.root = root;
            foreach (string record in File.ReadLines(Path.Combine(root, "catalog.tsv")))
            {
                string[] fields = record.Split('\t');
                if (fields.Length != 2 || fields[0].Length > 48 || !System.Text.RegularExpressions.Regex.IsMatch(fields[0], "^[a-z0-9_]+$") ||
                    !int.TryParse(fields[1], out int phases) || phases < 1 || phases > 144) throw new InvalidDataException("Bad Mameluk catalog row.");
                string action = fields[0];
                bool split = action.EndsWith("_upper", StringComparison.Ordinal) || action.EndsWith("_lower", StringComparison.Ordinal);
                var track = new Track { Phases = phases, Rows = new Row[phases * 8], Sprites = new Sprite[phases * 8] };
                int index = 0;
                foreach (string line in File.ReadLines(Path.Combine(root, action, "frames.tsv")))
                {
                    string[] f = line.Split('\t');
                    if (f.Length != (split ? 9 : 7) || index == track.Rows.Length) throw new InvalidDataException("Bad Mameluk frame row.");
                    var row = new Row { Page = Int(f[0]), Rect = new Rect(Int(f[1]), Int(f[2]), Int(f[3]), Int(f[4])), Pivot = new Vector2(Float(f[5]), Float(f[6])) };
                    if (row.Page < 0 || row.Page >= 40 || row.Rect.x < 0 || row.Rect.y < 0 || row.Rect.width < 1 || row.Rect.height < 1 ||
                        row.Pivot.x < 0 || row.Pivot.y < 0 || row.Pivot.x > 1 || row.Pivot.y > 1) throw new InvalidDataException("Mameluk frame bounds differ.");
                    if (split) row.Seat = new Vector2(Float(f[7]), Float(f[8]));
                    track.Rows[index++] = row;
                }
                if (index != track.Rows.Length) throw new InvalidDataException("Incomplete Mameluk track " + action);
                tracks.Add(action, track);
            }
            lamellar = tracks.ContainsKey("lamellar_saber_idle");
            foreach (string armour in lamellar ? new[] { "scale_", "lamellar_" } : new[] { "scale_" })
            foreach (string weapon in new[] { "saber_", "lance_" })
            {
                string prefix = armour + weapon;
                foreach (string action in new[] { "idle", "attentive", "walk", "gallop", "melee", "death", "arrow_death" }) Require(prefix + action);
                Require(prefix + "standing_0_lower");
                Require(prefix + "riding_0_lower");
                for (int aim = 0; aim < 8; aim++) { Require(prefix + "standing_" + aim + "_upper"); Require(prefix + "riding_" + aim + "_upper"); }
            }
        }

        internal string Armour(bool wantsLamellar) => wantsLamellar && lamellar ? "lamellar_" : "scale_";

        private void Require(string action)
        {
            if (!tracks.ContainsKey(action)) throw new InvalidDataException("Missing Mameluk track " + action);
        }

        private static int Int(string value) => int.Parse(value, CultureInfo.InvariantCulture);
        private static float Float(string value)
        {
            float n = float.Parse(value, CultureInfo.InvariantCulture);
            if (float.IsNaN(n) || float.IsInfinity(n)) throw new InvalidDataException("Nonfinite Mameluk pivot.");
            return n;
        }

        internal Vector2 Seat(string action, SpriteRoute.Frame frame)
        {
            Track track = tracks[action];
            return track.Rows[frame.Index(track.Phases)].Seat;
        }

        internal Sprite Get(string action, SpriteRoute.Frame frame, Func<string, bool> inUse, Vector2 offset,
            out Material material, out Vector2 seat)
        {
            Track track = tracks[action];
            track.LastUse = ++useClock;
            int index = frame.Index(track.Phases);
            Row row = track.Rows[index];
            seat = row.Seat;
            if (!track.Pages.TryGetValue(row.Page, out var page))
            {
                Shader shader = Shader.Find("Unlit/TeamColour");
                if (shader == null) throw new InvalidOperationException("The game team colour shader is unavailable.");
                string stem = Path.Combine(root, action, "page" + row.Page);
                Texture2D colour = Load(stem + ".png", action, track, inUse);
                Texture2D mask = Load(stem + "_m.png", action, track, inUse);
                if (colour.width != mask.width || colour.height != mask.height) throw new InvalidDataException("Mameluk mask dimensions differ.");
                material = new Material(shader);
                track.Owned.Add(material);
                material.SetTexture("_TeamMask", mask);
                material.SetFloat("_SpriteCutoff", 0);
                track.Pages.Add(row.Page, page = Tuple.Create(colour, material));
            }
            material = page.Item2;
            int x = Mathf.RoundToInt(offset.x), y = Mathf.RoundToInt(offset.y);
            bool shifted = x != 0 || y != 0;
            var key = (index, x, y);
            if (!shifted && track.Sprites[index] != null) return track.Sprites[index];
            if (shifted && track.Shifted.TryGetValue(key, out var existing)) return existing;
            if (row.Rect.xMax > page.Item1.width || row.Rect.yMax > page.Item1.height) throw new InvalidDataException("Mameluk frame exceeded its page.");
            var pivot = row.Pivot - new Vector2(x / row.Rect.width, y / row.Rect.height);
            var sprite = Sprite.Create(page.Item1, row.Rect, pivot, 64, 0, SpriteMeshType.FullRect);
            sprite.name = "Mameluk_" + action + "_" + index;
            track.Owned.Add(sprite);
            if (shifted)
            {
                track.Shifted.Add(key, sprite);
                if (track.Shifted.Count > 256) HasExcessCorrections = true;
            }
            else track.Sprites[index] = sprite;
            return sprite;
        }

        internal void TrimShifted(HashSet<Sprite> live)
        {
            HasExcessCorrections = false;
            foreach (var track in tracks.Values)
            {
                if (track.Shifted.Count <= 256) continue;
                var evict = new List<(int Frame, int X, int Y)>();
                foreach (var row in track.Shifted)
                {
                    if (!live.Contains(row.Value)) evict.Add(row.Key);
                    if (track.Shifted.Count - evict.Count <= 256) break;
                }
                foreach (var key in evict)
                {
                    Sprite sprite = track.Shifted[key];
                    track.Shifted.Remove(key);
                    track.Owned.Remove(sprite);
                    UnityEngine.Object.Destroy(sprite);
                }
            }
        }

        private Texture2D Load(string path, string action, Track track, Func<string, bool> inUse)
        {
            byte[] png = File.ReadAllBytes(path);
            if (png.Length < 24) throw new InvalidDataException("Truncated Mameluk atlas page.");
            int width = (png[16] << 24) | (png[17] << 16) | (png[18] << 8) | png[19];
            int height = (png[20] << 24) | (png[21] << 16) | (png[22] << 8) | png[23];
            if (width < 1 || height < 1 || width > 1024 || height > 1024)
                throw new InvalidDataException("Mameluk atlas exceeds its texture budget.");
            long required = (long)width * height * 4;
            while (bytes + required > ByteBudget)
            {
                Track oldest = null;
                foreach (var candidate in tracks)
                    if (candidate.Key != action && candidate.Value.Bytes != 0 && !inUse(candidate.Key) &&
                        (oldest == null || candidate.Value.LastUse < oldest.LastUse)) oldest = candidate.Value;
                if (oldest == null) throw new InvalidOperationException("Mameluk atlas budget has no inactive track to evict.");
                Evict(oldest);
            }
            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            track.Owned.Add(texture);
            if (!texture.LoadImage(png, true)) throw new InvalidDataException("Mameluk atlas decode failed.");
            bytes += required;
            track.Bytes += required;
            return texture;
        }

        private void Evict(Track track)
        {
            foreach (var item in track.Owned) if (item != null) UnityEngine.Object.Destroy(item);
            track.Owned.Clear();
            track.Pages.Clear();
            track.Shifted.Clear();
            Array.Clear(track.Sprites, 0, track.Sprites.Length);
            bytes -= track.Bytes;
            track.Bytes = 0;
        }

        public void Dispose()
        {
            foreach (var track in tracks.Values) Evict(track);
        }
    }
}
