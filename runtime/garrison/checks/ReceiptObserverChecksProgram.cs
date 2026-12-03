using System;
using System.Collections.Generic;
using System.Text.Json;

internal static class ReceiptObserverChecksProgram
{
    private static int Main()
    {
        var cases = ReceiptIsolationChecks.Cases();
        var rows = new List<CaseResult>(cases.Length);
        int passed = 0, failed = 0;
        foreach (var item in cases)
        {
            try
            {
                item.Body();
                passed++;
                rows.Add(new CaseResult(item.Name, true, string.Empty, string.Empty));
                Console.WriteLine("CASE PASS " + item.Name);
            }
            catch (Exception error)
            {
                failed++;
                string message = error.Message ?? string.Empty;
                if (message.Length > 1024) message = message.Substring(0, 1024);
                rows.Add(new CaseResult(item.Name, false, error.GetType().FullName ?? error.GetType().Name, message));
                Console.WriteLine("CASE FAIL " + item.Name + ": " + message);
            }
        }
        bool successful = failed == 0;
        Console.WriteLine("RECEIPT_OBSERVER_RESULT " + JsonSerializer.Serialize(new {
            schema = "garrison-canonical-receipt-observer-result/1",
            count = cases.Length, passed, failed, successful, cases = rows
        }));
        return successful ? 0 : 1;
    }

    private sealed record CaseResult(string name, bool passed, string errorType, string errorMessage);
}
