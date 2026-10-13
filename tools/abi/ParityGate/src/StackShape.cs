using System.Globalization;
using Mono.Cecil;
using Mono.Cecil.Cil;

namespace ParityGate;

// Expression form of one method body: the evaluation stack is simulated per basic block and every
// instruction becomes a node whose children are the values it pops. Instructions that push nothing
// (stores, branches, void calls, pop, ret, throw, ...) are statements, in IL order.
//
// Ordering is kept exactly: a statement is emitted only after every pending stack value that could be
// affected by it, or that has an effect itself, has been anchored in a numbered stack temporary
// ("%k := expr"). Values that cross a block boundary are written to "$out<i>" at the end of the block
// and read back as "$in<i>" at the start of the next one, so the form is deterministic for identical IL.
//
// relax = false: a faithful tree (used by A4 to find which instruction consumes a constant).
// relax = true (A6, README "Stack-shape normalization"): additionally
//   R1 pop of a side-effect-free load is dropped (constants, ldarg, ldloc, ldsfld, and ldfld through
//      'this' or through a pointer/by-ref argument; the possible fault of that dereference and the type
//      initializer trigger of ldsfld are not modelled and are listed in the notes);
//   R2 dup of a stable value (constant, or ldloc/ldarg of a variable whose address is never taken)
//      is the same as loading it again (this happens in both modes: it is exact);
//   R3 a local stored once and loaded once in the same block, never address-taken, whose stored value
//      is stable and whose source variable is not stored in between, is replaced by that value;
//   R4 a dead store (local never loaded, never address-taken; or a stack temporary never read) of a
//      droppable value is removed;
//   R5 castclass T applied to a value whose static type is exactly T is removed (identity);
//   R6 a local stored exactly once, never address-taken, and loaded only after that store in the same
//      block is a value name, written like a stack temporary ("var r = Make(); r.X = ..." and the
//      patch's "Make(); dup" compare equal).
// Temporaries are numbered by first appearance in the final form.
sealed class StackShape
{
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

    public sealed class Node
    {
        public string Text;                   // instruction text with operand, locals as placeholders
        public List<Node> Args = new();
        public int Index = -1;                // kept instruction index, -1 for synthetic leaves
        public VariableDefinition Local;      // ldloc / stloc / ldloca operand
        public ParameterDefinition Param;     // ldarg / starg / ldarga operand
        public string Temp;                   // "%k", "$in<i>", "$exc" leaves
        public string Defines;                // a "spill" statement: the temporary it defines
        public bool Stable, Droppable;
        public string StaticType;
        public string DropNote;
        public bool IsStatement;
        public string Label;                  // label line ("L3:") when this entry is a label, not a statement
    }

    public readonly List<Node> Statements = new();
    public readonly List<string> Notes = new();
    public readonly Dictionary<int, List<(int consumer, int position)>> Consumers = new();
    public readonly List<Instruction> Kept;
    public string Error;
    readonly IlView view;
    readonly MethodDefinition method;
    readonly Renderer r;
    readonly bool relax;
    readonly HashSet<VariableDefinition> addrLocals = new();
    readonly HashSet<ParameterDefinition> addrParams = new();
    int temps;

    StackShape(MethodDefinition m, Renderer r, bool keepNops, bool relax)
    {
        method = m;
        this.r = r;
        this.relax = relax;
        view = new IlView(m, keepNops);
        Kept = view.Kept;
    }

    public static StackShape Build(MethodDefinition m, Renderer r, bool keepNops, bool relax)
    {
        var s = new StackShape(m, r, keepNops, relax);
        if (!m.HasBody) { s.Error = "no body"; return s; }
        try
        {
            s.Run();
            if (relax && s.Error == null) s.Relax();
        }
        catch (ShapeException e) { s.Error = e.Message; }
        return s;
    }

    sealed class ShapeException : Exception
    {
        public ShapeException(string m) : base(m) { }
    }

    // ------------------------------------------------------------------ stack effects
    int Pops(Instruction ins)
    {
        var op = ins.OpCode;
        switch (op.StackBehaviourPop)
        {
            case StackBehaviour.Pop0: return 0;
            case StackBehaviour.Pop1:
            case StackBehaviour.Popi:
            case StackBehaviour.Popref: return 1;
            case StackBehaviour.Pop1_pop1:
            case StackBehaviour.Popi_pop1:
            case StackBehaviour.Popi_popi:
            case StackBehaviour.Popi_popi8:
            case StackBehaviour.Popi_popr4:
            case StackBehaviour.Popi_popr8:
            case StackBehaviour.Popref_pop1:
            case StackBehaviour.Popref_popi: return 2;
            case StackBehaviour.Popi_popi_popi:
            case StackBehaviour.Popref_popi_popi:
            case StackBehaviour.Popref_popi_popi8:
            case StackBehaviour.Popref_popi_popr4:
            case StackBehaviour.Popref_popi_popr8:
            case StackBehaviour.Popref_popi_popref: return 3;
            case StackBehaviour.PopAll: return -1;
            case StackBehaviour.Varpop:
                switch (op.Code)
                {
                    case Code.Ret: return method.ReturnType.MetadataType == MetadataType.Void ? 0 : 1;
                    case Code.Newobj: return ((MethodReference)ins.Operand).Parameters.Count;
                    case Code.Call:
                    case Code.Callvirt:
                    {
                        var mr = (MethodReference)ins.Operand;
                        return mr.Parameters.Count + (mr.HasThis && !mr.ExplicitThis ? 1 : 0);
                    }
                    case Code.Calli:
                    {
                        var cs = (CallSite)ins.Operand;
                        return cs.Parameters.Count + (cs.HasThis && !cs.ExplicitThis ? 1 : 0) + 1;
                    }
                    case Code.Jmp: return 0;
                }
                break;
        }
        throw new ShapeException("unknown pop behaviour of " + op.Name);
    }

    static int Pushes(Instruction ins)
    {
        var op = ins.OpCode;
        switch (op.StackBehaviourPush)
        {
            case StackBehaviour.Push0: return 0;
            case StackBehaviour.Push1:
            case StackBehaviour.Pushi:
            case StackBehaviour.Pushi8:
            case StackBehaviour.Pushr4:
            case StackBehaviour.Pushr8:
            case StackBehaviour.Pushref: return 1;
            case StackBehaviour.Push1_push1: return 2;
            case StackBehaviour.Varpush:
                if (ins.Operand is MethodReference mr) return mr.ReturnType.MetadataType == MetadataType.Void ? 0 : 1;
                if (ins.Operand is CallSite cs) return cs.ReturnType.MetadataType == MetadataType.Void ? 0 : 1;
                return 0;
        }
        throw new ShapeException("unknown push behaviour of " + op.Name);
    }

    static bool EndsBlock(Instruction ins) => ins.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch or FlowControl.Return or FlowControl.Throw;
    static bool Falls(Instruction ins) => ins.OpCode.FlowControl is not (FlowControl.Branch or FlowControl.Return or FlowControl.Throw);

    // ------------------------------------------------------------------ simulation
    void Run()
    {
        var kept = Kept;
        foreach (var ins in kept)
        {
            if (ins.OpCode.Code is Code.Ldloca && ins.Operand is VariableDefinition v) addrLocals.Add(v);
            if (ins.OpCode.Code is Code.Ldarga && ins.Operand is ParameterDefinition p) addrParams.Add(p);
        }
        var starts = new SortedSet<int> { 0 };
        foreach (var k in view.Labels.Keys) if (k < kept.Count) starts.Add(k);
        for (int i = 0; i < kept.Count; i++) if (EndsBlock(kept[i]) && i + 1 < kept.Count) starts.Add(i + 1);

        // Entry depth of every block.
        var depth = new Dictionary<int, int> { [0] = 0 };
        var exc = new HashSet<int>();
        foreach (var h in view.Body.ExceptionHandlers)
        {
            int hs = view.Index(h.HandlerStart);
            if (h.HandlerType is ExceptionHandlerType.Catch or ExceptionHandlerType.Filter) { depth[hs] = 1; exc.Add(hs); }
            else depth[hs] = 0;
            if (h.FilterStart != null) { int fs = view.Index(h.FilterStart); depth[fs] = 1; exc.Add(fs); }
            depth.TryAdd(view.Index(h.TryStart), 0);
        }
        var work = new Queue<int>(depth.Keys);
        var startList = starts.ToList();
        int BlockEnd(int s) { int ix = startList.BinarySearch(s); return ix + 1 < startList.Count ? startList[ix + 1] : kept.Count; }
        void Flow(int target, int d)
        {
            if (target >= kept.Count) return;
            if (depth.TryGetValue(target, out int known))
            {
                if (known != d) throw new ShapeException("inconsistent stack depth at " + view.LabelAt(target) + " (" + known + " vs " + d + ")");
                return;
            }
            depth[target] = d;
            work.Enqueue(target);
        }
        while (work.Count > 0)
        {
            int s = work.Dequeue();
            if (!starts.Contains(s)) throw new ShapeException("flow into the middle of a block at instruction " + s);
            int d = depth[s];
            int end = BlockEnd(s);
            for (int i = s; i < end; i++)
            {
                var ins = kept[i];
                int pop = Pops(ins);
                if (pop < 0) d = 0;
                else { d -= pop; if (d < 0) throw new ShapeException("stack underflow at @" + i); }
                d += Pushes(ins);
                if (ins.Operand is Instruction t) Flow(view.Index(t), ins.OpCode.Code is Code.Leave ? 0 : d);
                else if (ins.Operand is Instruction[] ts) foreach (var x in ts) Flow(view.Index(x), d);
                if (i == end - 1 && Falls(ins)) Flow(end, d);
            }
        }

        // Predecessor edges of every reachable block (for the values carried into it).
        foreach (int s in startList)
        {
            if (!depth.ContainsKey(s)) continue;
            int last = BlockEnd(s) - 1;
            if (last < s) continue;
            foreach (int succ in Successors(last)) preds[succ] = preds.TryGetValue(succ, out int n) ? n + 1 : 1;
        }

        foreach (int s in startList)
        {
            if (view.Labels.ContainsKey(s)) Statements.Add(new Node { Label = view.LabelAt(s) + ":" });
            if (!depth.TryGetValue(s, out int d))
            {
                Notes.Add("unreachable block at instruction " + s + " (simulated with an empty stack)");
                d = 0;
            }
            var stack = new List<Node>();
            outs.TryGetValue(s, out var incoming);
            bool allKnown = !exc.Contains(s) && incoming != null && preds.TryGetValue(s, out int np) && incoming.Count == np;
            for (int i = 0; i < d; i++)
            {
                if (exc.Contains(s) && i == 0) { stack.Add(new Node { Temp = "$exc", Stable = true, Droppable = true }); continue; }
                // A value every predecessor supplies as the same stable leaf (ldarg p0, ldloc v3, a constant)
                // is that leaf: nothing runs between the end of a predecessor and this block. Otherwise "$in<i>",
                // typed when all predecessors agree on the static type.
                var from = allKnown ? incoming.Select(o => o[i]).ToList() : null;
                if (from != null && from.All(x => x.Args.Count == 0 && x.Temp == null && x.Stable && SameLeaf(x, from[0])))
                {
                    stack.Add(from[0]);
                    continue;
                }
                string type = from != null && from.All(x => x.StaticType != null && x.StaticType == from[0].StaticType) ? from[0].StaticType : null;
                stack.Add(new Node { Temp = "$in" + i.ToString(Inv), Stable = true, Droppable = true, StaticType = type });
            }
            Block(s, BlockEnd(s), stack);
        }
        if (view.Labels.ContainsKey(kept.Count)) Statements.Add(new Node { Label = view.LabelAt(kept.Count) + ":" });
    }

    readonly Dictionary<int, int> preds = new();
    readonly Dictionary<int, List<Node[]>> outs = new();

    IEnumerable<int> Successors(int i)
    {
        var ins = Kept[i];
        if (ins.Operand is Instruction t && ins.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch) yield return view.Index(t);
        else if (ins.Operand is Instruction[] ts) foreach (var x in ts) yield return view.Index(x);
        if (Falls(ins) && i + 1 < Kept.Count) yield return i + 1;
    }

    static bool SameLeaf(Node x, Node y) =>
        x.Text == y.Text && x.Local == y.Local && x.Param == y.Param && x.Temp == y.Temp && x.Args.Count == 0 && y.Args.Count == 0;

    void Block(int start, int end, List<Node> stack)
    {
        for (int i = start; i < end; i++)
        {
            var ins = Kept[i];
            var code = ins.OpCode.Code;
            int pop = Pops(ins);
            bool last = i == end - 1;
            if (code == Code.Dup)
            {
                var top = Pop(stack, 1, i)[0];
                if (top.Stable) { stack.Add(top); stack.Add(top); }
                else
                {
                    var t = Spill(top);
                    stack.Add(t);
                    stack.Add(t);
                }
                if (last) Out(stack, i);
                continue;
            }
            if (code == Code.Pop)
            {
                var top = Pop(stack, 1, i)[0];
                if (relax && AllDroppable(top))
                {
                    var notes = Walk(top).Where(x => x.DropNote != null).Select(x => x.DropNote).Distinct().ToList();
                    Notes.Add("R1 dropped popped load @" + i + ": " + Render(top, null) + (notes.Count > 0 ? " (" + string.Join("; ", notes) + ")" : ""));
                    if (last) Out(stack, i);
                    continue;
                }
                Anchor(stack, null);
                Emit(MakeNode(ins, i, new List<Node> { top }));
                if (last) Out(stack, i);
                continue;
            }
            var args = pop < 0 ? new List<Node>() : Pop(stack, pop, i);
            if (pop < 0)
            {
                // leave: empties the stack; anything still pending that has an effect is anchored first.
                foreach (var p in stack.Where(p => !p.Droppable)) Emit(new Node { Text = "eval", Args = { p }, IsStatement = true });
                stack.Clear();
            }
            int push = Pushes(ins);
            var node = MakeNode(ins, i, args);
            if (push == 1)
            {
                stack.Add(node);
                if (last) Out(stack, i);
                continue;
            }
            // A statement: anchor every pending value it could reorder with, then the outgoing stack for a
            // block-ending branch, then the statement itself.
            Anchor(stack, ins);
            if (last && ins.OpCode.FlowControl is FlowControl.Branch or FlowControl.Cond_Branch) Out(stack, i);
            if (last && ins.OpCode.FlowControl is FlowControl.Return or FlowControl.Throw && stack.Count > 0)
                throw new ShapeException("values left on the stack at " + ins.OpCode.Name + " @" + i);
            Emit(node);
            if (last && Falls(ins) && ins.OpCode.FlowControl is not FlowControl.Cond_Branch) Out(stack, i);
        }
    }

    List<Node> Pop(List<Node> stack, int n, int at)
    {
        if (stack.Count < n) throw new ShapeException("stack underflow at @" + at);
        var args = stack.GetRange(stack.Count - n, n);
        stack.RemoveRange(stack.Count - n, n);
        return args;
    }

    void Emit(Node n)
    {
        n.IsStatement = true;
        Statements.Add(n);
    }

    string NewTemp() => "%" + (temps++).ToString(Inv);

    Node Spill(Node value)
    {
        var t = new Node { Temp = NewTemp(), Stable = true, Droppable = true, StaticType = value.StaticType };
        Emit(new Node { Text = "spill", Defines = t.Temp, Args = { value } });
        return t;
    }

    // Pending values that a statement could reorder with: everything that is not stable, and stable
    // loads of the variable this statement writes.
    void Anchor(List<Node> stack, Instruction writer)
    {
        VariableDefinition wl = null;
        ParameterDefinition wp = null;
        if (writer != null && writer.OpCode.Code == Code.Stloc) wl = writer.Operand as VariableDefinition;
        if (writer != null && writer.OpCode.Code == Code.Starg) wp = writer.Operand as ParameterDefinition;
        for (int k = 0; k < stack.Count; k++)
        {
            var p = stack[k];
            bool reads = wl != null && p.Local == wl || wp != null && p.Param == wp;
            if (p.Stable && !reads) continue;
            if (p.Temp != null && !reads) continue;
            stack[k] = Spill(p);
        }
    }

    void Out(List<Node> stack, int at)
    {
        if (stack.Count > 0)
        {
            var values = stack.ToArray();
            foreach (int succ in Successors(at))
            {
                if (!outs.TryGetValue(succ, out var list)) outs[succ] = list = new List<Node[]>();
                list.Add(values);
            }
        }
        for (int k = 0; k < stack.Count; k++) Emit(new Node { Text = "out $out" + k.ToString(Inv), Args = { stack[k] } });
        stack.Clear();
    }

    Node MakeNode(Instruction ins, int index, List<Node> args)
    {
        var code = ins.OpCode.Code;
        var n = new Node { Index = index, Args = args };
        if (ins.Operand is VariableDefinition v) n.Local = v;
        if (ins.Operand is ParameterDefinition p) n.Param = p;
        n.Text = n.Local != null ? ins.OpCode.Name : Il.Instr(ins, r, view.Body, view.Label, _ => "?");
        for (int k = 0; k < args.Count; k++)
            if (args[k].Index >= 0)
            {
                if (!Consumers.TryGetValue(args[k].Index, out var list)) Consumers[args[k].Index] = list = new List<(int, int)>();
                list.Add((index, k));
            }
        switch (code)
        {
            case Code.Ldc_I4:
            case Code.Ldc_I8:
            case Code.Ldc_R4:
            case Code.Ldc_R8:
            case Code.Ldnull:
            case Code.Ldstr:
                n.Stable = n.Droppable = true;
                n.StaticType = code == Code.Ldstr ? "[mscorlib]System.String" : null;
                break;
            case Code.Ldloc:
                n.Stable = !addrLocals.Contains(n.Local);
                n.Droppable = true;
                n.StaticType = r.Type(n.Local.VariableType);
                break;
            case Code.Ldarg:
                n.Stable = !addrParams.Contains(n.Param);
                n.Droppable = true;
                n.StaticType = n.Param == view.Body.ThisParameter || n.Param.Index < 0 ? r.Type(method.DeclaringType) : r.Type(n.Param.ParameterType);
                break;
            case Code.Ldsfld:
                n.Droppable = true;
                n.DropNote = "static field read; type initializer timing not modelled";
                n.StaticType = r.Type(((FieldReference)ins.Operand).FieldType);
                break;
            case Code.Ldfld:
            {
                var obj = args[0];
                bool viaThis = obj.Param != null && (obj.Param == view.Body.ThisParameter || obj.Param.Index < 0) && obj.Args.Count == 0;
                bool viaPointer = obj.Param != null && !viaThis && (obj.Param.ParameterType.IsPointer || obj.Param.ParameterType.IsByReference) && obj.Args.Count == 0;
                n.Droppable = viaThis || viaPointer;
                if (viaPointer) n.DropNote = "dereference of pointer/by-ref argument p" + obj.Param.Index.ToString(Inv) + "; a fault on an invalid pointer is not modelled";
                n.StaticType = r.Type(((FieldReference)ins.Operand).FieldType);
                break;
            }
            case Code.Castclass:
                n.StaticType = r.Type((TypeReference)ins.Operand);
                break;
            case Code.Call:
            case Code.Callvirt:
                n.StaticType = r.Type(((MethodReference)ins.Operand).ReturnType);
                break;
            case Code.Newobj:
                n.StaticType = r.Type(((MethodReference)ins.Operand).DeclaringType);
                break;
        }
        return n;
    }

    // ------------------------------------------------------------------ A6 relaxations R3-R5
    void Relax()
    {
        bool changed = true;
        int guard = 0;
        while (changed && guard++ < 10000)
        {
            changed = InlineOneTemp() || DropOneDeadStore();
        }
        NameSingleAssignments();
        changed = true;
        while (changed && guard++ < 20000) changed = DropOneDeadSpill();
        foreach (var s in Statements) FoldCasts(s);
    }

    // R6: a local stored once, never address-taken, whose loads all follow that store in its block
    // (a block entered only by falling through counts as the same block) holds one value: name it like a
    // stack temporary.
    void NameSingleAssignments()
    {
        var stores = new Dictionary<VariableDefinition, List<int>>();
        var loads = new Dictionary<VariableDefinition, List<(int stmt, Node leaf)>>();
        for (int si = 0; si < Statements.Count; si++)
        {
            var s = Statements[si];
            if (s.Label != null) continue;
            if (s.Local != null && s.Text == "stloc") { if (!stores.TryGetValue(s.Local, out var l)) stores[s.Local] = l = new List<int>(); l.Add(si); }
            foreach (var n in Walk(s))
                if (n.Local != null && n.Text == "ldloc" && !(ReferenceEquals(n, s)))
                {
                    if (!loads.TryGetValue(n.Local, out var l)) loads[n.Local] = l = new List<(int, Node)>();
                    l.Add((si, n));
                }
        }
        foreach (var (v, st) in stores)
        {
            if (st.Count != 1 || addrLocals.Contains(v) || !loads.TryGetValue(v, out var ld)) continue;
            int si = st[0];
            bool ok = true;
            foreach (var (sj, _) in ld)
            {
                if (sj <= si) { ok = false; break; }
                for (int k = si + 1; k <= sj && ok; k++) if (Statements[k].Label != null) ok = false;
            }
            if (!ok) continue;
            var key = NewTemp();
            var store = Statements[si];
            var type = store.Args[0].StaticType ?? r.Type(v.VariableType);
            foreach (var (_, leaf) in ld)
            {
                leaf.Temp = key;
                leaf.Local = null;
                leaf.Text = null;
                leaf.Stable = leaf.Droppable = true;
                leaf.StaticType = type;
            }
            store.Text = "spill";
            store.Defines = key;
            store.Local = null;
            Notes.Add("R6 single-assignment local (" + r.Type(v.VariableType) + ") written as a value at @" + store.Index);
        }
    }

    bool DropOneDeadSpill()
    {
        var used = new HashSet<string>();
        foreach (var s in Statements)
            foreach (var n in Walk(s))
                if (n.Temp != null) used.Add(n.Temp);
        for (int si = 0; si < Statements.Count; si++)
        {
            var s = Statements[si];
            if (s.Defines == null || used.Contains(s.Defines) || !AllDroppable(s.Args[0])) continue;
            var notes = Walk(s.Args[0]).Where(x => x.DropNote != null).Select(x => x.DropNote).Distinct().ToList();
            Notes.Add("R4 removed unread stack temporary := " + Render(s.Args[0], null, null) + (notes.Count > 0 ? " (" + string.Join("; ", notes) + ")" : ""));
            Statements.RemoveAt(si);
            return true;
        }
        return false;
    }

    static IEnumerable<Node> Walk(Node n)
    {
        yield return n;
        foreach (var a in n.Args)
            foreach (var x in Walk(a)) yield return x;
    }

    bool InlineOneTemp()
    {
        var stores = new Dictionary<VariableDefinition, List<int>>();
        var loads = new Dictionary<VariableDefinition, List<(int stmt, Node parent, int pos)>>();
        for (int si = 0; si < Statements.Count; si++)
        {
            var s = Statements[si];
            if (s.Label != null) continue;
            if (s.Local != null && s.Text == "stloc") { if (!stores.TryGetValue(s.Local, out var l)) stores[s.Local] = l = new List<int>(); l.Add(si); }
            foreach (var parent in Walk(s))
                for (int k = 0; k < parent.Args.Count; k++)
                {
                    var a = parent.Args[k];
                    if (a.Local != null && a.Text == "ldloc")
                    {
                        if (!loads.TryGetValue(a.Local, out var l)) loads[a.Local] = l = new List<(int, Node, int)>();
                        l.Add((si, parent, k));
                    }
                }
        }
        foreach (var (v, st) in stores)
        {
            if (st.Count != 1 || addrLocals.Contains(v) || !loads.TryGetValue(v, out var ld) || ld.Count != 1) continue;
            int si = st[0];
            var (sj, parent, pos) = ld[0];
            if (sj <= si) continue;
            bool sameBlock = true;
            for (int k = si + 1; k <= sj; k++) if (Statements[k].Label != null) { sameBlock = false; break; }
            if (!sameBlock) continue;
            var value = Statements[si].Args[0];
            if (value.Stable && value.Args.Count == 0)
            {
                bool clobbered = false;
                for (int k = si + 1; k < sj && !clobbered; k++)
                {
                    var s = Statements[k];
                    if (value.Local != null && s.Local == value.Local && s.Text == "stloc") clobbered = true;
                    if (value.Param != null && s.Param == value.Param && s.Text.StartsWith("starg", StringComparison.Ordinal)) clobbered = true;
                }
                if (clobbered) continue;
            }
            else
            {
                // A value with possible effects moves to its use only past pure work: every statement in between
                // stores a stable leaf into a local the value does not read, and everything the use statement
                // evaluates before it is a stable leaf. Its order relative to every effect is then unchanged.
                // If the value throws, a store moved ahead of it could be seen by a handler in this method, so
                // stores may sit in between only in a method without exception handlers.
                bool ok = sj == si + 1 || !view.Body.HasExceptionHandlers;
                var reads = Walk(value).Where(n => n.Local != null).Select(n => n.Local).ToHashSet();
                for (int k = si + 1; k < sj && ok; k++)
                {
                    var s = Statements[k];
                    ok = s.Label == null && s.Text == "stloc" && s.Local != null && s.Local != v && !reads.Contains(s.Local)
                        && s.Args.Count == 1 && s.Args[0].Stable && s.Args[0].Args.Count == 0;
                }
                if (ok)
                {
                    foreach (var n in PostOrder(Statements[sj]))
                    {
                        if (ReferenceEquals(n, parent.Args[pos])) break;
                        if (!(n.Stable && n.Args.Count == 0)) { ok = false; break; }
                    }
                }
                if (!ok) continue;
            }
            parent.Args[pos] = value;
            Notes.Add("R3 inlined single-use local (" + r.Type(v.VariableType) + ") := " + Render(value, null) + " at @" + Statements[si].Index);
            Statements.RemoveAt(si);
            return true;
        }
        return false;
    }

    bool DropOneDeadStore()
    {
        var loaded = new HashSet<VariableDefinition>();
        foreach (var s in Statements)
            foreach (var n in Walk(s))
                if (n.Local != null && n.Text is "ldloc" or "ldloca") loaded.Add(n.Local);
        for (int si = 0; si < Statements.Count; si++)
        {
            var s = Statements[si];
            if (s.Local == null || s.Text != "stloc" || loaded.Contains(s.Local) || addrLocals.Contains(s.Local)) continue;
            if (!AllDroppable(s.Args[0])) continue;
            var notes = Walk(s.Args[0]).Where(x => x.DropNote != null).Select(x => x.DropNote).Distinct().ToList();
            Notes.Add("R4 removed dead store of " + Render(s.Args[0], null) + " at @" + s.Index + (notes.Count > 0 ? " (" + string.Join("; ", notes) + ")" : ""));
            Statements.RemoveAt(si);
            return true;
        }
        return false;
    }

    static bool AllDroppable(Node n) => n.Droppable && n.Args.All(AllDroppable);

    // Evaluation order of a statement's operands (children left to right, then the node itself).
    static IEnumerable<Node> PostOrder(Node n)
    {
        foreach (var a in n.Args)
            foreach (var x in PostOrder(a)) yield return x;
        yield return n;
    }

    void FoldCasts(Node n)
    {
        for (int k = 0; k < n.Args.Count; k++)
        {
            var a = n.Args[k];
            FoldCasts(a);
            if (a.Index >= 0 && Kept[a.Index].OpCode.Code == Code.Castclass && a.Args.Count == 1 && a.Args[0].StaticType != null
                && a.Args[0].StaticType == a.StaticType)
            {
                Notes.Add("R5 removed identity castclass " + a.StaticType + " at @" + a.Index);
                n.Args[k] = a.Args[0];
            }
        }
    }

    // ------------------------------------------------------------------ rendering
    // Canonical text lines: locals renumbered by first use in the final form, then statements and labels,
    // then the exception clauses.
    public List<string> Lines()
    {
        var numbers = new Dictionary<VariableDefinition, int>();
        var tempNo = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var s in Statements)
            foreach (var n in Walk(s))
            {
                if (n.Local != null && !numbers.ContainsKey(n.Local)) numbers[n.Local] = numbers.Count;
                foreach (var k in new[] { n.Defines, n.Temp })
                    if (k != null && k.StartsWith("%", StringComparison.Ordinal) && !tempNo.ContainsKey(k)) tempNo[k] = "%" + tempNo.Count.ToString(Inv);
            }
        var lines = new List<string>();
        bool localloc = Kept.Any(i => i.OpCode.Code == Code.Localloc);
        if (numbers.Count > 0 || localloc) lines.Add(".initlocals " + (view.Body.InitLocals ? "true" : "false"));
        foreach (var (v, n) in numbers.OrderBy(p => p.Value)) lines.Add(".local v" + n.ToString(Inv) + " " + r.Type(v.VariableType));
        foreach (var s in Statements) lines.Add(s.Label ?? Render(s, numbers, tempNo));
        foreach (var h in view.Body.ExceptionHandlers) lines.Add(Il.Clause(h, r, view));
        return lines;
    }

    string Render(Node n, Dictionary<VariableDefinition, int> numbers, Dictionary<string, string> temps = null)
    {
        string T(string key) => temps != null && temps.TryGetValue(key, out var x) ? x : key;
        string head;
        if (n.Defines != null) head = "spill " + T(n.Defines);
        else if (n.Temp != null) head = T(n.Temp);
        else if (n.Local != null) head = n.Text + " v" + (numbers != null && numbers.TryGetValue(n.Local, out int k) ? k.ToString(Inv) : "?");
        else head = n.Text;
        if (n.Args.Count == 0) return head;
        // Operands in "{{ ... }}". Braces occur in IL text only inside quoted, escaped string literals.
        return head + " {{ " + string.Join(" , ", n.Args.Select(a => Render(a, numbers, temps))) + " }}";
    }
}
