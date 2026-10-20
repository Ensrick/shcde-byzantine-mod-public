// Explicit managed test boundary for actual SelectionBar source. These types do not
// activate Noesis, the game, native interop, Unity or MonoMod detours.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.ExceptionServices;
using System.Runtime.InteropServices;
using System.Threading;

namespace ByzantineUnits
{
    public static class SelectionBarBoundary
    {
        public sealed class Operation
        {
            public long Sequence;
            public object Target;
            public string Name;
            public int ThreadId;
            public override string ToString() => Sequence + ":" + Target.GetType().Name + "." + Name;
        }
        public static readonly List<Operation> Operations = new List<Operation>();
        public static Action<object, string> BeforeOperation;
        private static long sequence;
        public static void Hit(object target, string name)
        {
            var entry = new Operation { Sequence = Interlocked.Increment(ref sequence), Target = target,
                Name = name, ThreadId = Thread.CurrentThread.ManagedThreadId };
            lock (Operations) Operations.Add(entry);
            // Deliberately outside the record lock: a fixture may throw or re-enter.
            BeforeOperation?.Invoke(target, name);
        }
        public static void Reset()
        {
            BeforeOperation = null;
            lock (Operations) Operations.Clear();
            sequence = 0;
            MonoMod.RuntimeDetour.Hook.Registry.Clear();
            MonoMod.RuntimeDetour.Hook.BeforeOperation = null;
            EngineInterface.Reset();
            SHCDESE.API.GameUnitManagerAPI.Instance.Clear();
            SHCDESE.API.GameData.Instance = new SHCDESE.API.GameData();
            SHCDESE.API.GameNetworkAPI.Multiplayer = false;
            SHCDESE.API.GameNetworkAPI.BeforeRead = null;
            CrusaderDE.MainViewModel.SetInstance(null);
            Director.instance = new Director();
            Translate.Instance = new Translate();
            Noesis.Dispatcher.ResetCurrent();
        }
    }

    // The actual catalog supplies UnitVariant. Only its identity owner is doubled.
    internal sealed class UnitPlacement
    {
        internal readonly Dictionary<int, UnitVariant> Tags = new Dictionary<int, UnitVariant>();
        internal Action<int> BeforeReadTag;
        internal unsafe bool TryReadTag(int id, out int global, out UnitVariant variant,
            out int extra1, out int extra2)
        {
            SelectionBarBoundary.Hit(this, "TryReadTag"); BeforeReadTag?.Invoke(id);
            global = extra1 = extra2 = 0;
            if (!Tags.TryGetValue(id, out variant)) return false;
            if (SHCDESE.API.GameUnitManagerAPI.Instance.TryGetUnitById(id, out SHCDESE.Interop.GameUnit* unit))
                global = unchecked((int)unit->r_GlobalId);
            return true;
        }
    }
    internal static class UnitsPlugin
    {
        internal const string Guid = "ByzantineUnits";
        internal const string Version = "selection-bar-managed-boundary";
    }
}

namespace Noesis
{
    public enum Visibility { Visible, Hidden, Collapsed }
    public enum HorizontalAlignment { Left, Center, Right, Stretch }
    public enum VerticalAlignment { Top, Center, Bottom, Stretch }
    public struct Thickness
    {
        public double Left, Top, Right, Bottom;
        public Thickness(double all) { Left = Top = Right = Bottom = all; }
        public Thickness(double left, double top, double right, double bottom)
        { Left = left; Top = top; Right = right; Bottom = bottom; }
    }
    public sealed class DependencyProperty
    {
        public readonly string Name;
        public DependencyProperty(string name) { Name = name; }
    }
    public class BaseComponent
    {
        // Fixture control only. The real installed property is observed, not emulated.
        public bool IsDisposed { get; set; }
    }
    public sealed class Dispatcher
    {
        [ThreadStatic] private static Dispatcher current;
        private readonly Queue<Action> pending = new Queue<Action>();
        public readonly int ThreadId = Thread.CurrentThread.ManagedThreadId;
        public static Dispatcher CurrentDispatcher => current ?? (current = new Dispatcher());
        public bool CheckAccess()
        { ByzantineUnits.SelectionBarBoundary.Hit(this, "CheckAccess"); return Thread.CurrentThread.ManagedThreadId == ThreadId; }
        public int PendingCount { get { lock (pending) return pending.Count; } }
        public void BeginInvoke(Action action)
        {
            if (action == null) throw new ArgumentNullException(nameof(action));
            ByzantineUnits.SelectionBarBoundary.Hit(this, "BeginInvoke");
            lock (pending) pending.Enqueue(action);
        }
        public int Drain()
        {
            if (!CheckAccess()) throw new InvalidOperationException("Fixture dispatcher drained off its owner thread.");
            int count = 0;
            while (true)
            {
                Action action;
                lock (pending) { if (pending.Count == 0) return count; action = pending.Dequeue(); }
                ByzantineUnits.SelectionBarBoundary.Hit(this, "Drain.Invoke");
                action(); count++;
            }
        }
        public static void ResetCurrent() { current = null; }
    }
    public class DispatcherObject : BaseComponent
    {
        public Dispatcher Dispatcher { get; } = Noesis.Dispatcher.CurrentDispatcher;
        public int ThreadId => Dispatcher.ThreadId;
        public bool CheckAccess()
        { ByzantineUnits.SelectionBarBoundary.Hit(this, "CheckAccess"); return Dispatcher.CheckAccess(); }
    }
    public class DependencyObject : DispatcherObject
    {
        private readonly Dictionary<DependencyProperty, object> values = new Dictionary<DependencyProperty, object>();
        public Action<string> OnOperation;
        public void Touch(string name)
        {
            if (IsDisposed) throw new ObjectDisposedException(GetType().Name);
            if (!CheckAccess()) throw new InvalidOperationException("Fixture Noesis access off its owner thread.");
            ByzantineUnits.SelectionBarBoundary.Hit(this, name); OnOperation?.Invoke(name);
        }
        public object GetValue(DependencyProperty property)
        { Touch("GetValue:" + property.Name); values.TryGetValue(property, out object value); return value; }
        public void SetValue(DependencyProperty property, object value)
        { Touch("SetValue:" + property.Name); values[property] = value; }
    }
    public class ImageSource : DependencyObject
    {
        public byte[] Bytes;
    }
    public class Style { }
    public class ControlTemplate { }
    public class TranslateTransform : DependencyObject
    {
        private double y;
        public double Y { get { Touch("Y.get"); return y; } set { Touch("Y.set"); y = value; } }
    }
    public class FrameworkElement : DependencyObject
    {
        private Visibility visibility;
        private bool hitTest = true;
        public string Name;
        public Panel Parent { get; internal set; }
        public Visibility Visibility
        { get { Touch("Visibility.get"); return visibility; } set { Touch("Visibility.set"); visibility = value; } }
        public bool IsHitTestVisible
        { get { Touch("IsHitTestVisible.get"); return hitTest; } set { Touch("IsHitTestVisible.set"); hitTest = value; } }
    }
    public sealed class UIElementCollection : IEnumerable<FrameworkElement>
    {
        private readonly Panel owner;
        private readonly List<FrameworkElement> items = new List<FrameworkElement>();
        internal UIElementCollection(Panel owner) { this.owner = owner; }
        public int Count => items.Count;
        public FrameworkElement this[int index] => items[index];
        public int IndexOf(FrameworkElement item) { owner.Touch("Children.IndexOf"); return items.IndexOf(item); }
        public void Add(FrameworkElement item) { Insert(items.Count, item); }
        public void Insert(int index, FrameworkElement item)
        {
            owner.Touch("Children.Insert");
            if (item == null) throw new ArgumentNullException(nameof(item));
            if (item.Parent != null) throw new InvalidOperationException("Fixture element already has a parent.");
            items.Insert(index, item); item.Parent = owner;
        }
        public bool Remove(FrameworkElement item)
        {
            owner.Touch("Children.Remove");
            bool removed = items.Remove(item);
            if (removed && ReferenceEquals(item.Parent, owner)) item.Parent = null;
            return removed;
        }
        public void Clear()
        {
            owner.Touch("Children.Clear");
            foreach (FrameworkElement item in items) if (ReferenceEquals(item.Parent, owner)) item.Parent = null;
            items.Clear();
        }
        public IEnumerator<FrameworkElement> GetEnumerator() => items.GetEnumerator();
        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }
    public class Panel : FrameworkElement
    {
        public UIElementCollection Children { get; }
        public Panel() { Children = new UIElementCollection(this); }
    }
    public sealed class MouseButtonEventArgs : EventArgs { public bool Handled; }
    public sealed class MouseEventArgs : EventArgs { public bool Handled; }
    public delegate void MouseButtonEventHandler(object sender, MouseButtonEventArgs e);
    public delegate void MouseEventHandler(object sender, MouseEventArgs e);
    public class Button : FrameworkElement
    {
        public Style Style { get; set; }
        public ControlTemplate Template { get; set; }
        public double Width { get; set; }
        public double Height { get; set; }
        public Thickness Margin { get; set; }
        public HorizontalAlignment HorizontalAlignment { get; set; }
        public VerticalAlignment VerticalAlignment { get; set; }
        public TranslateTransform RenderTransform { get; set; }
        private MouseButtonEventHandler left, right;
        private MouseEventHandler enter, leave;
        public event MouseButtonEventHandler PreviewMouseLeftButtonDown
        { add { Touch("PreviewMouseLeftButtonDown.add"); left += value; } remove { Touch("PreviewMouseLeftButtonDown.remove"); left -= value; } }
        public event MouseButtonEventHandler PreviewMouseRightButtonDown
        { add { Touch("PreviewMouseRightButtonDown.add"); right += value; } remove { Touch("PreviewMouseRightButtonDown.remove"); right -= value; } }
        public event MouseEventHandler MouseEnter
        { add { Touch("MouseEnter.add"); enter += value; } remove { Touch("MouseEnter.remove"); enter -= value; } }
        public event MouseEventHandler MouseLeave
        { add { Touch("MouseLeave.add"); leave += value; } remove { Touch("MouseLeave.remove"); leave -= value; } }
        public MouseButtonEventHandler LeftHandlers => left;
        public MouseButtonEventHandler RightHandlers => right;
        public MouseEventHandler EnterHandlers => enter;
        public MouseEventHandler LeaveHandlers => leave;
        public int HandlerCount => (left?.GetInvocationList().Length ?? 0) + (right?.GetInvocationList().Length ?? 0) +
            (enter?.GetInvocationList().Length ?? 0) + (leave?.GetInvocationList().Length ?? 0);
        public MouseButtonEventArgs RaiseLeft()
        { Touch("RaiseLeft"); var e = new MouseButtonEventArgs(); left?.Invoke(this, e); return e; }
        public MouseButtonEventArgs RaiseRight()
        { Touch("RaiseRight"); var e = new MouseButtonEventArgs(); right?.Invoke(this, e); return e; }
        public void RaiseEnter() { Touch("RaiseEnter"); enter?.Invoke(this, new MouseEventArgs()); }
        public void RaiseLeave() { Touch("RaiseLeave"); leave?.Invoke(this, new MouseEventArgs()); }
    }
}

namespace BepInEx.Logging
{
    public sealed class ManualLogSource
    {
        public sealed class Entry { public string Level; public object Data; }
        public readonly List<Entry> Entries = new List<Entry>();
        public Action<string, object> BeforeLog;
        public ManualLogSource(string name = "selection-bar-fixture") { }
        private void Write(string level, object data)
        {
            ByzantineUnits.SelectionBarBoundary.Hit(this, "Log" + level);
            BeforeLog?.Invoke(level, data);
            Entries.Add(new Entry { Level = level, Data = data });
        }
        public void LogInfo(object data) => Write("Info", data);
        public void LogWarning(object data) => Write("Warning", data);
        public void LogError(object data) => Write("Error", data);
    }
}

namespace MonoMod.RuntimeDetour
{
    public sealed class Hook : IDisposable
    {
        public static readonly List<Hook> Registry = new List<Hook>();
        public static Action<Hook, string> BeforeOperation;
        public readonly MethodInfo Method;
        public readonly Delegate Callback;
        public Action<string> OnOperation;
        public bool Disposed, DisposedWhileInvoking;
        public int DisposeAttempts, DisposeCount;
        private int active;
        public int ActiveInvocations => Volatile.Read(ref active);
        public Hook(MethodInfo method, Delegate callback)
        {
            Method = method ?? throw new ArgumentNullException(nameof(method));
            Callback = callback ?? throw new ArgumentNullException(nameof(callback));
            Touch("Construct"); Registry.Add(this);
        }
        private void Touch(string name)
        { ByzantineUnits.SelectionBarBoundary.Hit(this, name); BeforeOperation?.Invoke(this, name); OnOperation?.Invoke(name); }
        public T GenerateTrampoline<T>()
        {
            Touch("GenerateTrampoline");
            // Open-instance delegates execute the declared original stub, not a detour.
            return (T)(object)Delegate.CreateDelegate(typeof(T), Method);
        }
        public static Hook For(string methodName)
        {
            for (int i = Registry.Count - 1; i >= 0; i--)
                if (Registry[i].Method.Name == methodName) return Registry[i];
            throw new KeyNotFoundException("No declared hook for " + methodName);
        }
        public object Invoke(params object[] arguments)
        {
            if (Disposed) throw new ObjectDisposedException(Method.Name);
            Interlocked.Increment(ref active);
            try
            {
                Touch("Invoke.Enter");
                try { return Callback.DynamicInvoke(arguments); }
                catch (TargetInvocationException error) when (error.InnerException != null)
                { ExceptionDispatchInfo.Capture(error.InnerException).Throw(); throw; }
            }
            finally { Interlocked.Decrement(ref active); Touch("Invoke.Exit"); }
        }
        public void Dispose()
        {
            DisposeAttempts++;
            if (ActiveInvocations != 0) DisposedWhileInvoking = true;
            Touch("Dispose");
            if (Disposed) return;
            Disposed = true; DisposeCount++;
        }
    }
}

public static class Enums
{
    public enum eTextSections { TEXT_BUBBLE_HELP_TEXT, TEXT_NEW_CTEXT }
    public enum GameActionCommand { Troops_DeSelectExceptType, Troops_DeSelectType }
}
public static class PropEx
{
    public static readonly Noesis.DependencyProperty Sprite1Property = new Noesis.DependencyProperty("Sprite1");
    public static readonly Noesis.DependencyProperty Sprite2Property = new Noesis.DependencyProperty("Sprite2");
    public static readonly Noesis.DependencyProperty Sprite3Property = new Noesis.DependencyProperty("Sprite3");
    public static void SetButtonVisibility(Noesis.Button button, Noesis.Visibility visibility)
    { ByzantineUnits.SelectionBarBoundary.Hit(button, "PropEx.SetButtonVisibility"); button.Visibility = visibility; }
}
public sealed class Translate
{
    public static Translate Instance = new Translate();
    public readonly Dictionary<string, string> Text = new Dictionary<string, string>();
    public Func<Enums.eTextSections, int, string> Lookup;
    public string lookUpText(Enums.eTextSections section, int index)
    {
        ByzantineUnits.SelectionBarBoundary.Hit(this, "lookUpText");
        if (Lookup != null) return Lookup(section, index);
        if (Text.TryGetValue(section + ":" + index, out string value)) return value;
        throw new KeyNotFoundException("No fixture translation.");
    }
}
public sealed class Director
{
    public static Director instance = new Director();
    public bool Paused;
    public int Tick;
    public int getSimTickCount() { ByzantineUnits.SelectionBarBoundary.Hit(this, "getSimTickCount"); return Tick; }
}
public static class EngineInterface
{
    // The actual SelectionBar obtains this private field by reflection.
    private static readonly object threadLock = new object();
    public sealed class ActionCall { public Enums.GameActionCommand Command; public int Zero, Type; }
    public static readonly List<ActionCall> GameActions = new List<ActionCall>();
    public static readonly List<int[]> SelectionChanges = new List<int[]>();
    public static Action<Enums.GameActionCommand, int, int> OnGameAction;
    public static Action<int[]> OnSelectionChanged;
    public static object EngineGate => threadLock;
    public static void GameAction(Enums.GameActionCommand command, int zero, int type)
    {
        ByzantineUnits.SelectionBarBoundary.Hit(typeof(EngineInterface), "GameAction.Enter");
        GameActions.Add(new ActionCall { Command = command, Zero = zero, Type = type });
        // Callbacks may throw before or after a fixture-selected external side effect.
        OnGameAction?.Invoke(command, zero, type);
        ByzantineUnits.SelectionBarBoundary.Hit(typeof(EngineInterface), "GameAction.Return");
    }
    public static void TroopSelectionChanged(int[] ids)
    {
        ByzantineUnits.SelectionBarBoundary.Hit(typeof(EngineInterface), "TroopSelectionChanged.Enter");
        var snapshot = (int[])ids.Clone(); SelectionChanges.Add(snapshot);
        OnSelectionChanged?.Invoke(snapshot);
        ByzantineUnits.SelectionBarBoundary.Hit(typeof(EngineInterface), "TroopSelectionChanged.Return");
    }
    public static void Reset()
    { GameActions.Clear(); SelectionChanges.Clear(); OnGameAction = null; OnSelectionChanged = null; }
}

namespace CrusaderDE
{
    public sealed class MainViewModel
    {
        private static MainViewModel instance;
        public static void SetInstance(MainViewModel value) { instance = value; }
        public static MainViewModel Current => instance;
        public Action<string> OnOperation;
        public int NativeLeftCount, NativeRightCount, ImageLoadCount;
        public Action<object> OnNativeLeft, OnNativeRight;
        public Func<byte[], Noesis.ImageSource> OnLoadImage;
        public readonly Dictionary<string, int> ChimpNames = new Dictionary<string, int>(StringComparer.Ordinal);
        private HUD_Troops troopPanel;
        private string rollover;
        public MainViewModel()
        {
            instance = this;
            foreach (ByzantineUnits.CarrierButton carrier in ByzantineUnits.SelectionBarPolicy.Carriers)
            { ChimpNames[carrier.Button] = carrier.Chimp; ChimpNames[carrier.ChimpName] = carrier.Chimp; }
        }
        private void Touch(string name)
        { ByzantineUnits.SelectionBarBoundary.Hit(this, name); OnOperation?.Invoke(name); }
        public HUD_Troops HUDTroopPanel
        { get { Touch("HUDTroopPanel.get"); return troopPanel; } set { Touch("HUDTroopPanel.set"); troopPanel = value; } }
        public string TroopsPanelRollover
        { get { Touch("TroopsPanelRollover.get"); return rollover; } set { Touch("TroopsPanelRollover.set"); rollover = value; } }
        public int getChimpEnum(string parameter)
        { Touch("getChimpEnum"); return parameter != null && ChimpNames.TryGetValue(parameter, out int type) ? type : 0; }
        public void TroopsLeftClickCommand(object parameter)
        { Touch("NativeLeft.Enter"); NativeLeftCount++; OnNativeLeft?.Invoke(parameter); Touch("NativeLeft.Return"); }
        public void TroopsRightClickCommand(object parameter)
        { Touch("NativeRight.Enter"); NativeRightCount++; OnNativeRight?.Invoke(parameter); Touch("NativeRight.Return"); }
        public Noesis.ImageSource LoadImageFile(byte[] bytes)
        {
            Touch("LoadImageFile"); ImageLoadCount++;
            return OnLoadImage != null ? OnLoadImage(bytes) : new Noesis.ImageSource { Bytes = (byte[])bytes.Clone() };
        }
    }
    public sealed class HUD_Troops : Noesis.FrameworkElement
    {
        // Exact member names consumed through reflection in the actual source.
        private readonly Noesis.TranslateTransform[] SelTroopPositions;
        private int pages = 1, currentPage;
        private readonly Noesis.Button RefButtonTroopPanelPage1, RefButtonTroopPanelPage2;
        public readonly Noesis.FrameworkElement RefTroopsPanelRollover = new Noesis.FrameworkElement();
        public readonly Noesis.FrameworkElement RefTroopsPanelRollover2 = new Noesis.FrameworkElement();
        public readonly Noesis.Panel Container = new Noesis.Panel();
        public readonly Dictionary<string, object> Names = new Dictionary<string, object>(StringComparer.Ordinal);
        public readonly Dictionary<int, int> Numbers = new Dictionary<int, int>();
        public readonly Dictionary<int, int> NativeY = new Dictionary<int, int>();
        public Action<HUD_Troops> OnNativeSetup, OnSelectedTroops;
        public int NativeSetupCount, SelectedTroopsCount;
        public int Pages { get => pages; set => pages = value; }
        public int CurrentPage { get => currentPage; set => currentPage = value; }
        public Noesis.Button Page1 => RefButtonTroopPanelPage1;
        public Noesis.Button Page2 => RefButtonTroopPanelPage2;
        public Noesis.TranslateTransform[] Positions => SelTroopPositions;
        public HUD_Troops()
        {
            SelTroopPositions = new Noesis.TranslateTransform[ByzantineUnits.SelectionBarPolicy.PageSize];
            for (int i = 0; i < SelTroopPositions.Length; i++) SelTroopPositions[i] = new Noesis.TranslateTransform();
            RefButtonTroopPanelPage1 = new Noesis.Button { Name = "ButtonTroopPanelPage1" };
            RefButtonTroopPanelPage2 = new Noesis.Button { Name = "ButtonTroopPanelPage2" };
            foreach (ByzantineUnits.CarrierButton carrier in ByzantineUnits.SelectionBarPolicy.Carriers)
            {
                var button = new Noesis.Button { Name = carrier.Button, Style = new Noesis.Style(),
                    Template = new Noesis.ControlTemplate(), Width = 32, Height = 32 };
                Names.Add(carrier.Button, button); Container.Children.Add(button); NativeY[carrier.Chimp] = carrier.Chimp;
            }
        }
        public object FindName(string name)
        { Touch("FindName:" + name); Names.TryGetValue(name, out object result); return result; }
        public void SetupSelectedTroops()
        {
            Touch("NativeSetup.Enter"); NativeSetupCount++;
            // No attempted native-layout emulation: the fixture chooses any original's effects.
            OnNativeSetup?.Invoke(this); Touch("NativeSetup.Return");
        }
        public void SelectedTroops()
        { Touch("SelectedTroops.Enter"); SelectedTroopsCount++; OnSelectedTroops?.Invoke(this); Touch("SelectedTroops.Return"); }
        public void HideAllSelectedTroops()
        {
            Touch("HideAllSelectedTroops");
            foreach (ByzantineUnits.CarrierButton carrier in ByzantineUnits.SelectionBarPolicy.Carriers)
                if (Names.TryGetValue(carrier.Button, out object item) && item is Noesis.Button button)
                    button.Visibility = Noesis.Visibility.Hidden;
        }
        public void HideAllSelectedTroopsNumbers() { Touch("HideAllSelectedTroopsNumbers"); Numbers.Clear(); }
        public int SetSelectedTroopVisible(int type)
        {
            Touch("SetSelectedTroopVisible:" + type);
            ByzantineUnits.CarrierButton carrier = ByzantineUnits.SelectionBarPolicy.CarrierOf(type);
            if (carrier != null && Names.TryGetValue(carrier.Button, out object item) && item is Noesis.Button button)
                button.Visibility = Noesis.Visibility.Visible;
            return NativeY.TryGetValue(type, out int y) ? y : type;
        }
        public void SetSelectedTroopPosition(int type, int slot)
        {
            Touch("SetSelectedTroopPosition:" + type);
            ByzantineUnits.CarrierButton carrier = ByzantineUnits.SelectionBarPolicy.CarrierOf(type);
            if (carrier != null && Names.TryGetValue(carrier.Button, out object item) && item is Noesis.Button button)
                button.RenderTransform = SelTroopPositions[slot];
        }
        public void ShowSelectedTroopsNumber(int slot, int count)
        { Touch("ShowSelectedTroopsNumber:" + slot); Numbers[slot] = count; }
    }
}

namespace SHCDESE.Interop.Enums
{
    public enum AliveState { NotAlive = 0, IsAlive = 2 }
}
namespace SHCDESE.Interop
{
    [StructLayout(LayoutKind.Sequential)]
    public struct GameUnit
    {
        public uint r_GlobalId;
        public Enums.AliveState r_AliveState;
        public int r_UnitChimp;
    }
}
namespace SHCDESE.API
{
    public sealed class GameState
    {
        public int[] selectedChimps = new int[0], selectedChimpTypes = new int[0];
        public int numSelectedChimps;
    }
    public sealed class GameData
    {
        public static GameData Instance = new GameData();
        public GameState lastGameState = new GameState();
        public void SetSelection(int[] ids, int[] types)
        { lastGameState = new GameState { selectedChimps = (int[])ids.Clone(), selectedChimpTypes = (int[])types.Clone(), numSelectedChimps = ids.Length }; }
    }
    public static class GameNetworkAPI
    {
        public static bool Multiplayer;
        public static Action BeforeRead;
        public static bool IsMultiplayerGame()
        { ByzantineUnits.SelectionBarBoundary.Hit(typeof(GameNetworkAPI), "IsMultiplayerGame"); BeforeRead?.Invoke(); return Multiplayer; }
    }
    public sealed unsafe class GameUnitManagerAPI
    {
        public static readonly GameUnitManagerAPI Instance = new GameUnitManagerAPI();
        private readonly Dictionary<int, IntPtr> units = new Dictionary<int, IntPtr>();
        public Action<int> BeforeLookup;
        public void Set(int id, uint global, int chimp, SHCDESE.Interop.Enums.AliveState alive = SHCDESE.Interop.Enums.AliveState.IsAlive)
        {
            if (!units.TryGetValue(id, out IntPtr address))
            { address = Marshal.AllocHGlobal(sizeof(SHCDESE.Interop.GameUnit)); units.Add(id, address); }
            *(SHCDESE.Interop.GameUnit*)address = new SHCDESE.Interop.GameUnit { r_GlobalId = global, r_UnitChimp = chimp, r_AliveState = alive };
        }
        public void Set(int id, int global, int chimp)
            => Set(id, unchecked((uint)global), chimp, SHCDESE.Interop.Enums.AliveState.IsAlive);
        public bool TryGetUnitById(int id, out SHCDESE.Interop.GameUnit* unit)
        {
            ByzantineUnits.SelectionBarBoundary.Hit(this, "TryGetUnitById"); BeforeLookup?.Invoke(id);
            bool found = units.TryGetValue(id, out IntPtr address); unit = (SHCDESE.Interop.GameUnit*)address; return found;
        }
        public void Remove(int id)
        { if (units.TryGetValue(id, out IntPtr address)) { Marshal.FreeHGlobal(address); units.Remove(id); } }
        public void Clear()
        { foreach (IntPtr address in units.Values) Marshal.FreeHGlobal(address); units.Clear(); BeforeLookup = null; }
    }
}
