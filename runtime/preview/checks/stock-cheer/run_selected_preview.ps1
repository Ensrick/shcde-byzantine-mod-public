param([ValidateSet('baseline','candidate')][string]$Mode,[string]$Output)
$ErrorActionPreference='Stop'
$p=$PSScriptRoot
if(Test-Path -LiteralPath $Output){throw 'Fresh output required'}
$watch=[Diagnostics.Stopwatch]::StartNew()
Add-Type -Path @("$p/qualification/$Mode/SelectedActualPreviewHost.cs","$p/source/HopliteCelebrateSequence.cs","$p/source/HopliteAlertSequence.cs") -CompilerOptions '/unsafe','/warnaserror','/nowarn:0649'
$compiled=$watch.Elapsed.TotalSeconds
$result=[PreviewStockProbe]::Run()
$watch.Stop()
$receipt=@{mode=$Mode;compileSeconds=$compiled;totalSeconds=$watch.Elapsed.TotalSeconds;powerShellVersion=$PSVersionTable.PSVersion.ToString();result=$result}
[IO.File]::WriteAllText($Output,($receipt|ConvertTo-Json -Depth 12)+"`n",[Text.UTF8Encoding]::new($false))
@{mode=$Mode;passed=$result.Passed;tests=$result.Tests;groups=$result.Groups.Count}|ConvertTo-Json -Compress
if(-not $result.Passed){exit 1}
