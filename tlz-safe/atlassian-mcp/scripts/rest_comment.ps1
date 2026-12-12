# REST add comment to one Jira issue (TLZ) - token from local protected store, never printed.
# Usage: $env:JIRA_ISSUE, $env:JIRA_BODY_FILE (UTF-8 wiki text), $env:JIRA_OUT
# ASCII-only: PowerShell 5.1 reads BOM-less .ps1 as cp1251 - all Cyrillic lives in the body file.
$ErrorActionPreference = "Stop"
$storeFile = $env:TLZ_TOKEN_STORE
$store = Get-Content -LiteralPath $storeFile -Raw | ConvertFrom-Json
$secure = ConvertTo-SecureString -String $store.JiraToken
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
$token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
$headers = @{ Authorization = "Bearer $token" }
$base = $store.JiraUrl.TrimEnd('/')
if (-not $env:JIRA_ISSUE -or -not $env:JIRA_BODY_FILE -or -not $env:JIRA_OUT) { Write-Output "JIRA_ISSUE/JIRA_BODY_FILE/JIRA_OUT required"; exit 1 }
$bodyText = [IO.File]::ReadAllText($env:JIRA_BODY_FILE, [Text.Encoding]::UTF8)
$payload = @{ body = $bodyText } | ConvertTo-Json -Depth 4
$bytes = [Text.Encoding]::UTF8.GetBytes($payload)
try {
    $r = Invoke-RestMethod -Uri "$base/rest/api/2/issue/$($env:JIRA_ISSUE)/comment" -Method Post -Headers $headers -ContentType "application/json; charset=utf-8" -Body $bytes
    [IO.File]::WriteAllText($env:JIRA_OUT, ($r | ConvertTo-Json -Depth 6), [Text.Encoding]::UTF8)
    Write-Output ("OK comment id=" + $r.id)
} catch {
    $resp = $_.Exception.Response
    if ($resp) { Write-Output ("HTTP " + [int]$resp.StatusCode) } else { Write-Output ("NO RESPONSE: " + $_.Exception.Message) }
    exit 1
}
