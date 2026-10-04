<#
.SYNOPSIS
Read-only check for personal data in tracked or staged text: absolute user paths, e-mail
addresses, session links and mojibake. Exit code 1 when anything is found.

.EXAMPLE
pwsh -NoProfile -File tools/check_personal_paths.ps1            # all tracked text files
pwsh -NoProfile -File tools/check_personal_paths.ps1 -Staged    # only what is staged for commit
#>
param(
    [switch]$Staged,
    [string]$Pattern = 'Users[\\/]+[A-Za-z]+[\\/]|codex-runtimes|truthisfact|dan\.john|claude\.ai/code/session|â€|Ã'
)
$ErrorActionPreference = 'Stop'
$root = git rev-parse --show-toplevel
if (-not $root) { throw 'Not inside a git repository.' }
Set-Location $root
$self = 'tools/check_personal_paths.ps1'
if ($Staged) {
    $hits = git diff --cached -U0 | Select-String -Pattern "^\+.*($Pattern)" | Where-Object { $_.Line -notmatch [regex]::Escape($self) }
} else {
    $hits = git grep -I -n -E $Pattern -- . ":!$self" 2>$null
}
if ($hits) {
    $hits | ForEach-Object { Write-Output $_ }
    Write-Output ("{0} line(s) with personal data. Replace absolute paths with repo-relative ones, arguments or environment variables." -f @($hits).Count)
    exit 1
}
Write-Output 'No personal paths, e-mails, session links or mojibake found.'
exit 0
