# REST edit of one Jira issue (TLZ) - bypass for fields where mcp-atlassian hangs
# (versions / epic / description). Token from the same local protected store; never printed.
#
# Usage:
#   $env:TLZ_ISSUE      = 'TLZ-<N>'        # required
#   $env:TLZ_AFFECTED   = '1.4.0'         # optional, default 1.4.0 (affected version)
#   $env:TLZ_FIXVER     = '1.5.0'         # optional, when set -> fixVersions added
#   $env:TLZ_EPIC       = 'TLZ-<N>'        # optional, when set -> customfield_<FIELD_ID> set
#   $env:TLZ_DESC       = '1'             # optional, when set -> description replaced
#   $env:TLZ_DESC_FILE  = 'C:/.../desc.txt' # required when TLZ_DESC=1, UTF-8 wiki text
#
# Rules encoded here (do not violate):
#   - This .ps1 is ASCII-only: PowerShell 5.1 reads BOM-less scripts as cp1251 and
#     Cyrillic in here-strings turns to mojibake. All text lives in UTF-8 files read
#     via [IO.File]::ReadAllText(path, [Text.Encoding]::UTF8).
#   - Body must be UTF-8 bytes with 'application/json; charset=utf-8' (else 400).
#   - Versions/epic/description are the fields mcp-atlassian hangs on - use this
#     script for them; assignee/priority/labels work fine through mcp updates.
#   - The version must exist in /rest/api/2/project/TLZ/versions (absent => 400).
#   - Read the issue back after the PUT: a hung mcp call may apply changes without
#     answering, and the server may silently drop unsupported fields.
$ErrorActionPreference = "Stop"
$storeFile = $env:TLZ_TOKEN_STORE
$store = Get-Content -LiteralPath $storeFile -Raw | ConvertFrom-Json
function Convert-ProtectedToken {
    param([Parameter(Mandatory = $true)][string]$EncryptedToken)
    $secure = ConvertTo-SecureString -String $EncryptedToken
    $ptr = [IntPtr]::Zero
    try {
        $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    } finally {
        if ($ptr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    }
}
if (-not $env:TLZ_ISSUE) { Write-Output "TLZ_ISSUE is required"; exit 1 }
$token = Convert-ProtectedToken $store.JiraToken
$headers = @{ Authorization = "Bearer $token" }
$base = $store.JiraUrl.TrimEnd('/')
$fields = @{ versions = @(@{ name = $(if ($env:TLZ_AFFECTED) { $env:TLZ_AFFECTED } else { "1.4.0" }) }) }
if ($env:TLZ_FIXVER) { $fields["fixVersions"] = @(@{ name = $env:TLZ_FIXVER }) }
if ($env:TLZ_EPIC)   { $fields["customfield_<FIELD_ID>"] = $env:TLZ_EPIC }
if ($env:TLZ_DESC -eq "1") {
    if (-not $env:TLZ_DESC_FILE) { Write-Output "TLZ_DESC_FILE is required when TLZ_DESC=1"; exit 1 }
    $fields["description"] = [IO.File]::ReadAllText($env:TLZ_DESC_FILE, [Text.Encoding]::UTF8)
}
$payload = @{ fields = $fields } | ConvertTo-Json -Depth 6
$bodyBytes = [Text.Encoding]::UTF8.GetBytes($payload)
try {
    $put = Invoke-WebRequest -Uri "$base/rest/api/2/issue/$($env:TLZ_ISSUE)" -Method Put `
        -Headers $headers -ContentType "application/json; charset=utf-8" -Body $bodyBytes -UseBasicParsing
    Write-Output ("HTTP " + $put.StatusCode)
} catch {
    $r = $_.Exception.Response
    if ($r) {
        Write-Output ("HTTP " + [int]$r.StatusCode)
        try { $sr = New-Object IO.StreamReader($r.GetResponseStream()); Write-Output $sr.ReadToEnd() }
        catch { Write-Output ("BODY READ FAILED: " + $_.Exception.Message) }
    } else { Write-Output ("NO RESPONSE: " + $_.Exception.Message) }
    exit 1
}
