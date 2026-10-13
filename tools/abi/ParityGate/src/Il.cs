using System.Globalization;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;

namespace ParityGate;

// A method body as comparable text.
//   Lines     - what is compared: one line per header item, label, instruction and exception clause.
//   Display   - the same lines with each instruction's index ("@12  "), for reports.
//   LineInstr - for each line, the kept-instruction index it shows, or -1 (header, label, clause).
sealed class IlBody
{
    public readonly List<string> Lines = new();
    public readonly List<string> Display = new();
    public readonly List<int> LineInstr = new();
}

// The kept instructions of one body and its branch labels. Shared by the line normalizer (Il.Body)
// and the stack-shape builder (StackShape).
sealed class IlView
{
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    public readonly MethodBody Body;
    public readonly List<Instruction> Kept = new();
    readonly Dictionary<Instruction, int> map = new();
    // kept index (Kept.Count = end of body) -> label number, by rank of the target among all targets.
    public readonly SortedDictionary<int, int> Labels = new();

    public IlView(MethodDefinition m, bool keepNops)
    {
        Body = m.Body;
        Body.SimplifyMacros();
        var all = Body.Instructions;
        foreach (var ins in all) if (keepNops || ins.OpCode.Code != Code.Nop) Kept.Add(ins);
        var keptIndex = new Dictionary<Instruction, int>(Kept.Count);
        for (int i = 0; i < Kept.Count; i++) keptIndex[Kept[i]] = i;
        // Every original instruction maps to itself or, for a dropped nop, to the next kept one.
        int next = Kept.Count;
        for (int i = all.Count - 1; i >= 0; i--)
        {
            if (keptIndex.TryGetValue(all[i], out int k)) next = k;
            map[all[i]] = next;
        }
        var targets = new SortedSet<int>();
        foreach (var ins in Kept)
        {
            if (ins.Operand is Instruction t) targets.Add(Index(t));
            else if (ins.Operand is Instruction[] ts) foreach (var x in ts) targets.Add(Index(x));
        }
        foreach (var h in Body.ExceptionHandlers)
        {
            targets.Add(Index(h.TryStart));
            targets.Add(Index(h.TryEnd));
            targets.Add(Index(h.HandlerStart));
            targets.Add(Index(h.HandlerEnd));
            if (h.FilterStart != null) targets.Add(Index(h.FilterStart));
        }
        targets.Remove(int.MinValue);
        int n = 0;
        foreach (var t in targets) Labels[t] = n++;
    }

    // Kept index of an instruction (Kept.Count for "end of body"), int.MinValue when unknown.
    public int Index(Instruction t)
    {
        if (t == null) return Kept.Count;
        return map.TryGetValue(t, out int k) ? k : int.MinValue;
    }

    public string Label(Instruction t)
    {
        int k = Index(t);
        if (k == int.MinValue) return "L?" + t.Offset.ToString(Inv);
        return "L" + Labels[k].ToString(Inv);
    }

    public string LabelAt(int keptIndex) => "L" + Labels[keptIndex].ToString(Inv);
}

// IL normalization (README "Normalization rules"):
//   - short and long opcode forms are the same instruction (SimplifyMacros: br.s/br, ldc.i4.s/ldc.i4.N/ldc.i4,
//     ldloc.N/ldloc.s/ldloc, ldarg.N/ldarg.s/ldarg, leave.s/leave, ...);
//   - nop is dropped (no semantics); a branch or handler boundary on a nop moves to the next instruction;
//   - branch targets, switch tables and handler boundaries are labels (L0, L1, ...) numbered by the rank
//     of their target among all targets of the body; each target carries its label line, so one inserted
//     instruction that is not a target changes no other line;
//   - locals are renumbered by first use (v0 is the first local the IL touches); a local the IL never
//     touches is not compared, and .initlocals is compared only when a used local or localloc exists;
//   - metadata tokens are written as full names (Renderer), compiler-generated names as canonical names;
//   - max stack is not compared (writers recompute it).
// Kept exactly: every opcode, constant (floats by bit pattern), string literal, call/field/type operand
// with its assembly scope, parameter index, and the exception clauses in order.
static class Il
{
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

    public static IlBody Body(MethodDefinition m, Renderer r, bool keepNops)
    {
        var result = new IlBody();
        if (!m.HasBody)
        {
            result.Lines.Add(".nobody");
            result.Display.Add(".nobody");
            result.LineInstr.Add(-1);
            return result;
        }
        var view = new IlView(m, keepNops);
        var kept = view.Kept;
        var localNo = new Dictionary<VariableDefinition, int>();
        foreach (var ins in kept)
            if (ins.Operand is VariableDefinition v && !localNo.ContainsKey(v)) localNo[v] = localNo.Count;
        bool localloc = kept.Any(i => i.OpCode.Code == Code.Localloc);
        void Header(string s)
        {
            result.Lines.Add(s);
            result.Display.Add(s);
            result.LineInstr.Add(-1);
        }
        if (localNo.Count > 0 || localloc) Header(".initlocals " + (view.Body.InitLocals ? "true" : "false"));
        foreach (var (v, n) in localNo.OrderBy(p => p.Value)) Header(".local v" + n.ToString(Inv) + " " + r.Type(v.VariableType));
        for (int i = 0; i <= kept.Count; i++)
        {
            if (view.Labels.ContainsKey(i)) Header(view.LabelAt(i) + ":");
            if (i == kept.Count) break;
            string line = Instr(kept[i], r, view.Body, view.Label, v => "v" + localNo[v].ToString(Inv));
            result.Lines.Add(line);
            result.Display.Add("@" + i.ToString(Inv).PadRight(4) + " " + line);
            result.LineInstr.Add(i);
        }
        foreach (var h in view.Body.ExceptionHandlers) Header(Clause(h, r, view));
        return result;
    }

    public static string Clause(ExceptionHandler h, Renderer r, IlView view)
    {
        string kind = h.HandlerType switch
        {
            ExceptionHandlerType.Catch => "catch " + r.Type(h.CatchType),
            ExceptionHandlerType.Filter => "filter " + view.Label(h.FilterStart),
            ExceptionHandlerType.Finally => "finally",
            ExceptionHandlerType.Fault => "fault",
            _ => h.HandlerType.ToString(),
        };
        return ".try " + view.Label(h.TryStart) + ".." + view.Label(h.TryEnd) + " " + kind + " handler " + view.Label(h.HandlerStart) + ".." + view.Label(h.HandlerEnd);
    }

    public static string Instr(Instruction ins, Renderer r, MethodBody body, Func<Instruction, string> target, Func<VariableDefinition, string> local)
    {
        string op = ins.OpCode.Name;
        switch (ins.Operand)
        {
            case null: return op;
            case Instruction t: return op + " " + target(t);
            case Instruction[] ts: return op + " (" + string.Join(",", ts.Select(target)) + ")";
            case VariableDefinition v: return op + " " + local(v);
            case ParameterDefinition p: return op + " " + (p == body.ThisParameter || p.Index < 0 ? "this" : "p" + p.Index.ToString(Inv));
            case string s: return op + " " + Renderer.Quote(s);
            case MethodReference mr: return op + " " + r.Method(mr);
            case FieldReference fr: return op + " " + r.Field(fr);
            case TypeReference tr: return op + " " + r.Type(tr);
            case CallSite cs: return op + " " + r.CallSite(cs);
            case float f: return op + " " + f.ToString("R", Inv) + " (0x" + BitConverter.SingleToInt32Bits(f).ToString("X8", Inv) + ")";
            case double d: return op + " " + d.ToString("R", Inv) + " (0x" + BitConverter.DoubleToInt64Bits(d).ToString("X16", Inv) + ")";
            case IFormattable x: return op + " " + x.ToString(null, Inv);
            default: return op + " " + ins.Operand;
        }
    }

    // Literal strings a body loads.
    public static IEnumerable<string> Literals(MethodDefinition m)
    {
        if (!m.HasBody) yield break;
        foreach (var ins in m.Body.Instructions)
            if (ins.OpCode.Code == Code.Ldstr && ins.Operand is string s) yield return s;
    }
}
