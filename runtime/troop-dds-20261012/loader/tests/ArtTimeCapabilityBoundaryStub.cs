// Explicit consumer-test boundary. The production time adapter is separately
// compiled against captured SE and tested under its actual copied Mono.
using System;
namespace ByzantineTroopDds
{
    public static class ArtTimeCapability
    {
        public const string Capability="existing-constructed-time-provider;initialization-attempt-observed";
        public const bool SubscriberCompletionVerified=false;
        public static int Queries;
        public static bool ContractAccepted=true;
        public static string FailureReason="time-contract-refused";
        public static bool Throw;
        public static bool TryBind(out Func<int> tick,out string reason)
        {
            Queries++;tick=null;reason=FailureReason;
            if(Throw)throw new InvalidOperationException("capability boundary fault");
            if(!ContractAccepted)return false;
            var existing=SHCDESE.API.GameTimeManagerAPI.PeekExisting();
            if(existing==null){reason="time-provider-not-created";return false;}
            if(existing.Attempt!=1){reason="time-initialization-attempt-unobserved";return false;}
            tick=()=>existing.CaptureTimeStamp().CapturedGameTick;reason=Capability;return true;
        }
        public static void Ready()
        {
            ContractAccepted=true;FailureReason="time-contract-refused";Throw=false;
            SHCDESE.API.GameTimeManagerAPI.PrepareExisting();
            SHCDESE.API.GameTimeManagerAPI.Throw=false;
        }
    }
}
