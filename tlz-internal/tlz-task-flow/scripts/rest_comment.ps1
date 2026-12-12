# REST add comment to one Jira issue (token from the same local protected store; never printed).
# Usage: $env:JIRA_ISSUE='TLZ-<N>'; $env:JIRA_BODY_FILE='C:/.../body.txt'; $env:JIRA_OUT='C:/.../resp.json'
#   powershell -NoProfile -ExecutionPolicy Bypass -File rest_comment.ps1
# Rules: script is ASCII-only (PS 5.1 reads BOM-less .ps1 as cp1251); body is UTF-8 file;
#        request body must be UTF-8 bytes with charset (else 400 on Cyrillic).
$ErrorActionPreference = "Stop"
$storeFile = $env:TLZ_TOKEN_STORE
$store = Get-Content -LiteralPath $storeFile -Raw | ConvertFrom-Json
$secure = ConvertTo-SecureString -String $store.JiraToken
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
$token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
$headers = @{ Authorization = "Bearer $token" }
$base = $store.JiraUrl.TrimEnd('/')
if (-not $env:JIRA_ISSUE -or -not $env:JIRA_BODY_FILE -or -not $env:JIRA_OUT) {
    Write-Output "JIRA_ISSUE / JIRA_BODY_FILE / JIRA_OUT required"; exit 1
}
$bodyText = [IO.File]::ReadAllText($env:JIRA_BODY_FILE, [Text.Encoding]::UTF8)
$payload = @{ body = $bodyText } | ConvertTo-Json -Depth 4
$bytes = [Text.Encoding]::UTF8.GetBytes($payload)
try {
    $r = Invoke-RestMethod -Uri "$base/rest/api/2/issue/$($env:JIRA_ISSUE)/comment" -Method Post `
        -Headers $headers -ContentType "application/json; charset=utf-8" -Body $bytes
    [IO.File]::WriteAllText($env:JIRA_OUT, ($r | ConvertTo-Json -Depth 6), [Text.Encoding]::UTF8)
    Write-Output ("OK comment id=" + $r.id)
} catch {
    $resp = $_.Exception.Response
    if ($resp) { Write-Output ("HTTP " + [int]$resp.StatusCode) } else { Write-Output ("NO RESPONSE: " + $_.Exception.Message) }
    exit 1
}
