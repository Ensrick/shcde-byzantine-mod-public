using System;
using System.IO;

/// <summary>
/// TeamMaskChecks.Check (runtime/units/checks) on each atlas folder given: the red pixels across its mask pages
/// and whether they agree with its manifest. Exit code 1 when any atlas disagrees.
/// </summary>
internal static class Program
{
    private static int Main(string[] args)
    {
        int failures = 0;
        foreach (string atlas in args)
        {
            string name = Path.GetFileName(Path.GetDirectoryName(Path.GetFullPath(atlas))) + "/" + Path.GetFileName(atlas);
            string text = TeamMaskChecks.Check(atlas, name, (ok, message) =>
            {
                Console.WriteLine((ok ? "PASS " : "FAIL ") + message);
                if (!ok) failures++;
            });
            Console.WriteLine($"RESULT {atlas}: {text}");
        }
        return failures == 0 ? 0 : 1;
    }
}
