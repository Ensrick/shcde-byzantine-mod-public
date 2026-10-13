using System.Text;

namespace ParityGate;

// Line diff (longest common subsequence after trimming the common prefix and suffix) and unified output.
static class TextDiff
{
    public enum Op { Equal, Delete, Insert }

    public readonly record struct Edit(Op Op, int A, int B);

    const long MaxCells = 64L * 1024 * 1024;

    public static List<Edit> Diff(IReadOnlyList<string> a, IReadOnlyList<string> b)
    {
        var edits = new List<Edit>(Math.Max(a.Count, b.Count) + 4);
        int pre = 0;
        while (pre < a.Count && pre < b.Count && a[pre] == b[pre]) pre++;
        int suf = 0;
        while (suf < a.Count - pre && suf < b.Count - pre && a[a.Count - 1 - suf] == b[b.Count - 1 - suf]) suf++;
        for (int i = 0; i < pre; i++) edits.Add(new Edit(Op.Equal, i, i));
        int n = a.Count - pre - suf, m = b.Count - pre - suf;
        if (n == 0 || m == 0 || (long)n * m > MaxCells)
        {
            for (int i = 0; i < n; i++) edits.Add(new Edit(Op.Delete, pre + i, pre));
            for (int j = 0; j < m; j++) edits.Add(new Edit(Op.Insert, pre + n, pre + j));
        }
        else
        {
            // dir: 0 = take both (equal), 1 = delete a[i], 2 = insert b[j]; computed backwards.
            var dir = new byte[(long)n * m];
            var below = new int[m + 1];
            var row = new int[m + 1];
            for (int i = n - 1; i >= 0; i--)
            {
                row[m] = 0;
                for (int j = m - 1; j >= 0; j--)
                {
                    long cell = (long)i * m + j;
                    if (a[pre + i] == b[pre + j]) { row[j] = below[j + 1] + 1; dir[cell] = 0; }
                    else if (below[j] >= row[j + 1]) { row[j] = below[j]; dir[cell] = 1; }
                    else { row[j] = row[j + 1]; dir[cell] = 2; }
                }
                (below, row) = (row, below);
            }
            int x = 0, y = 0;
            while (x < n && y < m)
            {
                switch (dir[(long)x * m + y])
                {
                    case 0: edits.Add(new Edit(Op.Equal, pre + x, pre + y)); x++; y++; break;
                    case 1: edits.Add(new Edit(Op.Delete, pre + x, pre + y)); x++; break;
                    default: edits.Add(new Edit(Op.Insert, pre + x, pre + y)); y++; break;
                }
            }
            for (; x < n; x++) edits.Add(new Edit(Op.Delete, pre + x, pre + m));
            for (; y < m; y++) edits.Add(new Edit(Op.Insert, pre + n, pre + y));
        }
        for (int i = 0; i < suf; i++) edits.Add(new Edit(Op.Equal, a.Count - suf + i, b.Count - suf + i));
        return edits;
    }

    public sealed class Hunks
    {
        public string Unified = "";
        public List<string> BaselineLines = new();
        public List<string> CandidateLines = new();
        public int Deleted, Inserted;
        public bool Truncated;
    }

    // Unified diff with context. displayA/displayB give the text shown for each line (for IL, with the
    // instruction index); the comparison itself always uses a/b.
    public static Hunks Unified(IReadOnlyList<string> a, IReadOnlyList<string> b, IReadOnlyList<string> displayA = null,
        IReadOnlyList<string> displayB = null, int context = 3, int maxLines = 160)
    {
        displayA ??= a;
        displayB ??= b;
        var edits = Diff(a, b);
        var h = new Hunks();
        var sb = new StringBuilder();
        int lines = 0;
        var changed = new List<int>();
        for (int i = 0; i < edits.Count; i++) if (edits[i].Op != Op.Equal) changed.Add(i);
        h.Deleted = edits.Count(e => e.Op == Op.Delete);
        h.Inserted = edits.Count(e => e.Op == Op.Insert);
        int k = 0;
        while (k < changed.Count)
        {
            int start = Math.Max(0, changed[k] - context);
            int end = changed[k];
            while (k < changed.Count && changed[k] <= end + 2 * context + 1) { end = changed[k]; k++; }
            end = Math.Min(edits.Count - 1, end + context);
            int aStart = edits[start].A, bStart = edits[start].B;
            int aLen = 0, bLen = 0;
            for (int i = start; i <= end; i++)
            {
                if (edits[i].Op != Op.Insert) aLen++;
                if (edits[i].Op != Op.Delete) bLen++;
            }
            string header = "@@ -" + (aStart + 1) + "," + aLen + " +" + (bStart + 1) + "," + bLen + " @@";
            sb.Append(header).Append('\n');
            // Hunk boundaries are marked in the per-side snippets too, so separate regions never read as one.
            h.BaselineLines.Add(header);
            h.CandidateLines.Add(header);
            for (int i = start; i <= end; i++)
            {
                var e = edits[i];
                if (lines >= maxLines) { h.Truncated = true; break; }
                switch (e.Op)
                {
                    case Op.Equal:
                        sb.Append(' ').Append(displayA[e.A]).Append('\n');
                        h.BaselineLines.Add(" " + displayA[e.A]);
                        h.CandidateLines.Add(" " + displayB[e.B]);
                        break;
                    case Op.Delete:
                        sb.Append('-').Append(displayA[e.A]).Append('\n');
                        h.BaselineLines.Add("-" + displayA[e.A]);
                        break;
                    default:
                        sb.Append('+').Append(displayB[e.B]).Append('\n');
                        h.CandidateLines.Add("+" + displayB[e.B]);
                        break;
                }
                lines++;
            }
            if (h.Truncated) { sb.Append("... (truncated)\n"); break; }
        }
        h.Unified = sb.ToString();
        return h;
    }
}
