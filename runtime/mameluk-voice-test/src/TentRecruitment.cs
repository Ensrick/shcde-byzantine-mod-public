using ByzantineMountedHybrid;
using ByzantineSdk;
using CrusaderDE;
using Noesis;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using Path = System.IO.Path;
using Transform = Noesis.Transform;

namespace MamelukVoiceTest
{
    internal sealed unsafe partial class Runtime
    {
        internal static int Price { get; set; } = 240;
        private readonly Queue<Tuple<int, uint>> paidSpeech = new Queue<Tuple<int, uint>>();
        private readonly TentTile tentTile = new TentTile();
        private GameRecruitmentAPI.RecruitmentSession hiring;
        private RecruitmentOffer offer;
        private IDisposable hybrid;
        private MamelukSprites sprites;
        private byte[] portrait, panelArt;
        private bool attemptedRecruitment;
        internal bool ArtAvailable => sprites?.Available == true;
        private bool TentTestOrArtReady => ArtAvailable || (sprites == null && PaidProbeEnabled());
        internal void PaintUnits() => sprites?.Flush();

        private void UpdateRecruitment()
        {
            if (!attemptedRecruitment)
            {
                attemptedRecruitment = true;
                string art = Path.Combine(directory, "art");
                bool hasBank = File.Exists(Path.Combine(art, "catalog.tsv"));
                if (!hasBank && !PaidProbeEnabled())
                {
                    log.LogWarning("[MMVOX] tent unavailable because the Mameluk animation bank is missing.");
                    return;
                }
                if (!GameRecruitmentAPI.IsAvailable || Price <= 0)
                    throw new InvalidOperationException("Mameluk requires the SDK recruitment service and a positive price.");

                portrait = File.ReadAllBytes(Path.Combine(art, "portrait.png"));
                panelArt = File.ReadAllBytes(Path.Combine(art, "arabian-tent.png"));
                if (hasBank) sprites = new MamelukSprites(art, ReadVisualIdentity, Evidence);
                if (hasBank) hybrid = HybridUnits.RegisterIdentityProvider("arabian:mameluk", ReadHybridIdentity, new HybridSettings());
                offer = new RecruitmentOffer("arabian:mameluk", eChimps.CHIMP_TYPE_ARAB_HORSEMAN, Price,
                    new UnitGoodCosts(eGoods32.STORED_NULL, eGoods32.STORED_NULL, eGoods32.STORED_NULL, eGoods32.STORED_NULL));
                hiring = GameRecruitmentAPI.CreateSession(IsArabianTent, CanPlay,
                    candidate => Ready && !failed && TentTestOrArtReady && ReferenceEquals(offer, candidate), OnPaid);
                Evidence("registry", "key=Mameluk fields=saved_identity,sprite_assignment hook=SDK_recruitment,visual_interpolate stats_written=none");
                Evidence("profile", $"key=Mameluk carrier=74 origin=ArabianTent gold={Price} " +
                    (hasBank ? "art=private_atlas hybrid=exact_identity" : "art=fixture_carrier hybrid=disabled_for_fixture"));
            }
            if (hiring == null) return;

            var vm = EditorPanel.VM();
            int buildingId = SelectedTent(vm);
            if (!TentTestOrArtReady || !IsArabianTent(buildingId)) tentTile.Detach();
            else
            {
                tentTile.Update(vm, portrait, panelArt, Price, () => SubmitCurrentTent(vm), log);
                tentTile.RefreshAffordability(buildingId, () => hiring.CanRecruit(buildingId, offer));
            }
            PlayPaidSpeech();
            ProbeTent(vm);
        }

        private bool CanPlay()
        {
            var vm = EditorPanel.VM();
            return vm != null && !vm.IsMapEditorMode && Director.instance?.SimRunning == true &&
                GameData.Instance?.lastGameState != null && !GameNetworkAPI.IsMultiplayerGame();
        }

        private int SelectedTent(MainViewModel vm)
        {
            // The native Barracks and Arabian recruitment panels use different sub-modes.
            if (vm == null || !CanPlay() || !vm.Show_HUD_Building ||
                GameData.Instance.app_sub_mode != (int)global::Enums.InBuildingModes.INSIDE_MERCPOST ||
                vm.HUDBuildingPanel?.RefMercPostPanel?.Visibility != Visibility.Visible) return 0;
            return GameData.Instance.lastGameState.in_structure;
        }

        private bool IsArabianTent(int id)
        {
            if (id <= 0) return false;
            lock (gate)
                return GameBuildingManagerAPI.Instance.TryGetBuildingById(id, out GameBuilding* building) && building != null &&
                    building->r_GlobalId != 0 && building->r_AliveState == AliveState.IsAlive &&
                    building->r_BuildingType == eStructs.STRUCT_CAMPGROUND &&
                    building->r_PlayerIdOwner == GamePlayerManagerAPI.Instance.GetLocalPlayerId();
        }

        private bool SubmitCurrentTent(MainViewModel vm)
        {
            if (!ReferenceEquals(vm, EditorPanel.VM()) || hiring == null || !Ready || !TentTestOrArtReady) return false;
            int id = SelectedTent(vm);
            if (id <= 0) return false;
            bool accepted = IsArabianTent(id) && hiring.RequestRecruitment(id, offer);
            Evidence("counter", $"key=Mameluk tent={id} queued={accepted} gold={Price}");
            return accepted;
        }

        private void OnPaid(RecruitmentReservation reservation)
        {
            lock (gate)
            {
                if (!Ready || failed || !ReferenceEquals(reservation.Offer, offer) || reservation.GoldPaid != Price ||
                    !ids.Add(reservation.UnitGlobalId)) return;
                if (paidSpeech.Count < 8) paidSpeech.Enqueue(Tuple.Create(reservation.UnitId, reservation.UnitGlobalId));
                if (tentProbeEnabled == true && tentProbeStage == TentProbeStage.Settle && reservation.BuildingId == tentProbeBuilding)
                {
                    tentProbeUnit = reservation.UnitId;
                    tentProbeGlobal = reservation.UnitGlobalId;
                }
                Evidence("sight", $"key=Mameluk source=paid_tent slot={reservation.UnitId} global={reservation.UnitGlobalId} " +
                    $"building={reservation.BuildingId}/{reservation.BuildingGlobalId} gold_paid={reservation.GoldPaid} " +
                    $"readback={ids.Has(reservation.UnitGlobalId, VoicePolicy.Carrier)}");
            }
        }

        private void PlayPaidSpeech()
        {
            Tuple<int, uint> bark;
            lock (gate)
            {
                if (paidSpeech.Count == 0) return;
                bark = paidSpeech.Dequeue();
                paidSpeech.Clear();
                if (!CanPlay() || !GameUnitManagerAPI.Instance.TryGetUnitById(bark.Item1, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != bark.Item2 || unit->r_AliveState != AliveState.IsAlive ||
                    unit->r_ControllableForPlayerId != GamePlayerManagerAPI.Instance.GetLocalPlayerId() ||
                    (unit->r_UnitChimp != offer.Carrier && unit->r_TransformIntoUnitOfType != offer.Carrier)) return;
            }
            const string name = "MamelukRider_Recruit1.wav";
            if (Clip(name) == null) throw new InvalidOperationException("Mameluk recruitment clip was unavailable.");
            Evidence("counter", $"key=Mameluk speech=paid_recruit global={bark.Item2} batch={Application.isBatchMode}");
            if (tentProbeEnabled == true && bark.Item2 == tentProbeGlobal) tentProbeBark = true;
            if (!Application.isBatchMode)
                MyAudioManager.Instance.PlaySpeech(2, "*", "byzantinevoice://" + VoicePolicy.Prefix + name, true, true, false, false);
        }

        private uint ReadVisualIdentity(int id, out int speed, out bool selected, out int owner, out MamelukLoadout loadout)
        {
            speed = 0;
            selected = false;
            owner = -1;
            loadout = default;
            lock (gate)
            {
                if (failed || GameNetworkAPI.IsMultiplayerGame() || !GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* unit) ||
                    unit == null || (int)unit->r_AliveState == 0 || !ids.Get(unit->r_GlobalId, (int)unit->r_UnitChimp, out loadout)) return 0;
                // The carrier uses the native movement bonus to distinguish a walk from a run.
                speed = unchecked((short)unit->r_SpeedBonus);
                selected = (ushort)unit->r_UnitSelected != 0;
                owner = unit->r_ControllableForPlayerId;
                return unit->r_GlobalId;
            }
        }

        private int ReadHybridIdentity(int id)
        {
            lock (gate) return IsSpeaker(id) && GameUnitManagerAPI.Instance.TryGetUnitById(id, out GameUnit* unit) &&
                unit->r_GlobalId <= int.MaxValue ? (int)unit->r_GlobalId : 0;
        }

        private void DisposeRecruitment()
        {
            tentTile.Detach();
            hiring?.Dispose(); hiring = null;
            hybrid?.Dispose(); hybrid = null;
            sprites?.Dispose(); sprites = null;
            lock (gate) paidSpeech.Clear();
        }
    }

    internal sealed class TentTile
    {
        private Grid parent;
        private Button button;
        private ToggleButton mamelukPortrait;
        private Image tentBackdrop;
        private ImageSource originalBackdrop, installedBackdrop;
        private static readonly string[] Arabian = { "CHIMP_TYPE_ARAB_BOW", "CHIMP_TYPE_ARAB_SLAVE", "CHIMP_TYPE_ARAB_SLINGER",
            "CHIMP_TYPE_ARAB_ASSASIN", "CHIMP_TYPE_ARAB_HORSEMAN", "CHIMP_TYPE_ARAB_SWORDSMAN", "CHIMP_TYPE_ARAB_GRENADIER" };
        private static readonly string[] Rally = { "MAPPER_PLACE_ASSEMBLY_POINTM1", "MAPPER_PLACE_ASSEMBLY_POINTM3",
            "MAPPER_PLACE_ASSEMBLY_POINTM5", "MAPPER_PLACE_ASSEMBLY_POINTM4", "MAPPER_PLACE_ASSEMBLY_POINTM2",
            "MAPPER_PLACE_ASSEMBLY_POINTM7", "MAPPER_PLACE_ASSEMBLY_POINTM6" };
        private readonly Dictionary<FrameworkElement, Tuple<Transform, Transform, Thickness, Thickness>> transforms =
            new Dictionary<FrameworkElement, Tuple<Transform, Transform, Thickness, Thickness>>();
        private int lastBuildingId;
        private float refreshAt;
        internal bool IsAttached => button != null && parent?.Children.Contains(button) == true;

        internal void Update(MainViewModel vm, byte[] portrait, byte[] panelArt, int gold, Action buy, BepInEx.Logging.ManualLogSource log)
        {
            HUD_Buildings hud = vm.HUDBuildingPanel;
            if (parent == hud.RefMercPostPanel) return;
            Detach();
            ToggleButton[] vanilla = { hud.RefRecruitArabBowButton, hud.RefRecruitArabSlaveButton, hud.RefRecruitArabSlingerButton,
                hud.RefRecruitArabAssassinButton, hud.RefRecruitArabHorseArcherButton, hud.RefRecruitArabSwordsmanButton, hud.RefRecruitArabGrenadierButton };
            Grid panel = hud.RefMercPostPanel;
            if (vanilla.Any(tile => tile == null || !panel.Children.Contains(tile)) || panel.ActualWidth <= 0) return;
            var buttons = panel.Children.OfType<Button>().ToArray();
            Button[] purchases = Arabian.Select(key => ByCommand(buttons, key)).ToArray();
            Button[] rallies = Rally.Select(key => ByCommand(buttons, key)).ToArray();
            Button[] bedouin = hud.RefBedouinStockadePanel.Children.OfType<Button>()
                .Where(item => item.CommandParameter?.ToString()?.StartsWith("CHIMP_TYPE_BEDOUIN_", StringComparison.Ordinal) == true)
                .OrderBy(item => item.Margin.Left).ToArray();
            if (bedouin.Length != 8 || purchases.Any(item => item == null) || rallies.Any(item => item == null))
                throw new InvalidOperationException("The native Arabian/Bedouin recruitment or rally controls differ.");
            float first = bedouin[0].Margin.Left;
            float pitch = (bedouin[7].Margin.Left - first) / 7;
            float width = Math.Min(bedouin[0].Width, pitch);
            if (pitch < 20 || pitch > 140 || width <= 0 || first + 7 * pitch + width > panel.ActualWidth ||
                bedouin.Where((item, i) => Math.Abs(item.Margin.Left - first - i * pitch) > 1).Any())
                throw new InvalidOperationException("The native Bedouin recruitment controls do not form the expected eight-slot row.");

            ImageSource source = vm.LoadImageFile(portrait) ?? throw new InvalidDataException("Mameluk portrait could not be loaded.");
            Image backdrop = panel.Children.OfType<Image>().FirstOrDefault(item => item.Width == panel.Width && item.Height == panel.Height)
                ?? throw new InvalidOperationException("The Arabian tent backdrop was not found.");
            ImageSource background = vm.LoadImageFile(panelArt) ?? throw new InvalidDataException("The eight-slot Arabian artwork could not be loaded.");
            parent = panel;
            tentBackdrop = backdrop;
            originalBackdrop = backdrop.Source;
            installedBackdrop = backdrop.Source = background;
            for (int i = 0; i < vanilla.Length; i++)
            {
                float left = first + i * pitch;
                Button hit = purchases[i];
                ToggleButton art = vanilla[i];
                float artWidth = Math.Max(art.ActualWidth, 1);
                float artHeight = Math.Max(art.ActualHeight, 1);
                float scale = Math.Min(1, (width - 2) / artWidth);
                Fit(hit, left, width / hit.Width, 1, 0, bedouin[i].Margin.Bottom);
                Fit(art, left + (width - artWidth * scale) / 2, scale, scale, artHeight * (1 - scale), bedouin[i].Margin.Bottom);
                Fit(rallies[i], left + 45, 1, 1, 0, rallies[i].Margin.Bottom);
            }
            mamelukPortrait = new ToggleButton
            {
                Name = "RecruitMamelukPortrait", Style = vanilla[0].Style, Width = width - 4, Height = 102,
                IsHitTestVisible = false, HorizontalAlignment = HorizontalAlignment.Left,
                VerticalAlignment = VerticalAlignment.Bottom,
                Margin = new Thickness(first + 7 * pitch + 2, 0, 0, bedouin[7].Margin.Bottom)
            };
            PropEx.SetSprite1(mamelukPortrait, source);
            PropEx.SetSprite2(mamelukPortrait, source);
            PropEx.SetSprite3(mamelukPortrait, source);
            PropEx.SetSprite4(mamelukPortrait, source);
            PropEx.SetImageButtonDisabledOpacity(mamelukPortrait, .5);
            panel.Children.Add(mamelukPortrait);
            button = new Button
            {
                Name = "RecruitMameluk", Style = purchases[0].Style, ToolTip = $"Mameluk · {gold} gold",
                Width = width, Height = bedouin[7].Height,
                HorizontalAlignment = HorizontalAlignment.Left, VerticalAlignment = VerticalAlignment.Bottom,
                Margin = new Thickness(first + 7 * pitch, 0, 0, bedouin[7].Margin.Bottom)
            };
            button.MouseEnter += (_, __) => mamelukPortrait.IsChecked = true;
            button.MouseLeave += (_, __) => mamelukPortrait.IsChecked = false;
            button.Click += (_, __) => { if (mamelukPortrait?.IsEnabled == true) buy(); };
            Panel.SetZIndex(button, 32);
            panel.Children.Add(button);
            log.LogInfo($"[MMVOX] tent=attached slots=8 pitch={pitch:F2} width={width:F2} gold={gold}");
        }

        private static Button ByCommand(IEnumerable<Button> group, string key) =>
            group.SingleOrDefault(item => string.Equals(item.CommandParameter?.ToString(), key, StringComparison.Ordinal));

        private void Fit(FrameworkElement control, float left, float sx, float sy, float dy, float bottom)
        {
            var original = control.RenderTransform;
            var before = control.Margin;
            var after = new Thickness(before.Left, before.Top, before.Right, bottom);
            var fitted = new TransformGroup();
            if (original != null) fitted.Children.Add(original);
            fitted.Children.Add(new ScaleTransform(sx, sy));
            fitted.Children.Add(new TranslateTransform(left - before.Left, dy));
            transforms.Add(control, Tuple.Create(original, (Transform)fitted, before, after));
            control.Margin = after;
            control.RenderTransform = fitted;
        }

        internal void RefreshAffordability(int id, Func<bool> available)
        {
            if (button == null || (lastBuildingId == id && Time.realtimeSinceStartup < refreshAt)) return;
            lastBuildingId = id;
            refreshAt = Time.realtimeSinceStartup + .25f;
            mamelukPortrait.IsEnabled = available();
        }

        internal void Detach()
        {
            foreach (var pair in transforms)
            {
                if (ReferenceEquals(pair.Key.RenderTransform, pair.Value.Item2)) pair.Key.RenderTransform = pair.Value.Item1;
                if (pair.Key.Margin.Equals(pair.Value.Item4)) pair.Key.Margin = pair.Value.Item3;
            }
            transforms.Clear();
            if (tentBackdrop != null && ReferenceEquals(tentBackdrop.Source, installedBackdrop))
                tentBackdrop.Source = originalBackdrop;
            tentBackdrop = null;
            originalBackdrop = installedBackdrop = null;
            if (button != null) parent?.Children.Remove(button);
            if (mamelukPortrait != null) parent?.Children.Remove(mamelukPortrait);
            button = null;
            mamelukPortrait = null;
            parent = null;
            lastBuildingId = 0;
        }
    }
}
