# Batch-create Jira issues in project TLZ via REST (mcp-atlassian hangs on version fields).
# Token comes from the same local protected store as run-mcp-atlassian.ps1; never printed.
#
# Usage (PowerShell):
#   $env:TLZ_MANIFEST = 'C:/.../manifest.json'   # UTF-8 JSON array:
#     [ { "summary": ..., "type": "ОШИБКА|Улучшение", "epic": "TLZ-<N>",
#         "relates": "TLZ-<N>", "descfile": "C:/.../desc01.txt" }, ... ]
#   powershell -NoProfile -ExecutionPolicy Bypass -File rest_create_issues.ps1
#
# Rules encoded here (do not violate):
#   - All Cyrillic lives in the manifest / desc files (UTF-8); this .ps1 is ASCII-only
#     because PowerShell 5.1 reads BOM-less .ps1 as cp1251 (mojibake).
#   - Bodies are UTF-8 byte arrays with "application/json; charset=utf-8" (else 400).
#   - The fix version must exist: absent version => HTTP 400; have the user create it
#     (JQL by an absent version silently returns TOTAL 0, not an error).
#   - issueLink POST works via REST: link type by ID (10001 "Зависимость"),
#     headers must include X-Atlassian-Token: no-check, use -MaximumRedirection 0.
#     PS 5.1 may throw "Object reference not set" on the empty 201 body AFTER a
#     successful link - never treat that exception as failure and never retry the
#     POST (duplicates are not deduped); the script verifies via GET issuelinks.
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
$token = Convert-ProtectedToken $store.JiraToken
$headers = @{ Authorization = "Bearer $token" }
$base = $store.JiraUrl.TrimEnd('/')
$affected = if ($env:TLZ_AFFECTED) { $env:TLZ_AFFECTED } else { "1.4.0" }
$fix = if ($env:TLZ_FIXVER) { $env:TLZ_FIXVER } else { "1.5.0" }
$epicField = "customfield_<FIELD_ID>"  # Epic Link field in the target project
$manifest = [IO.File]::ReadAllText($env:TLZ_MANIFEST, [Text.Encoding]::UTF8) | ConvertFrom-Json
$created = @()
foreach ($t in $manifest) {
    $desc = [IO.File]::ReadAllText($t.descfile, [Text.Encoding]::UTF8)
    $f = @{
        project     = @{ key = "TLZ" }
        summary     = $t.summary
        issuetype   = @{ name = $t.type }
        description = $desc
        priority    = @{ name = "Medium" }
        labels      = @("<company>")
        assignee    = @{ name = "GimmeMetal" }
        versions    = @(@{ name = $affected })
        fixVersions = @(@{ name = $fix })
    }
    if ($t.epic) { $f[$epicField] = $t.epic }
    if ($t.region) { $f["customfield_<FIELD_ID>"] = @{ value = $t.region } }  # Region (select) - required on create; default from manifest, never a .ps1 literal (cp1251)
    $body = @{ fields = $f } | ConvertTo-Json -Depth 6
    $bytes = [Text.Encoding]::UTF8.GetBytes($body)
    try {
        $r = Invoke-RestMethod -Uri "$base/rest/api/2/issue" -Method Post `
            -Headers $headers -ContentType "application/json; charset=utf-8" -Body $bytes
        Write-Output ("CREATED " + $r.key + " [" + $t.type + "] epic=" + $t.epic)
        $created += @{ key = $r.key; relates = $t.relates }
    } catch {
        $rr = $_.Exception.Response
        $code = if ($rr) { [int]$rr.StatusCode } else { 0 }
        $detail = ""
        try { $sr = New-Object IO.StreamReader($rr.GetResponseStream()); $detail = $sr.ReadToEnd() } catch {}
        Write-Output ("FAILED HTTP " + $code + " :: " + $detail.Substring(0, [Math]::Min(300, $detail.Length)))
    }
}
foreach ($c in $created) {
    if (-not $c.relates) { continue }
    $linkHeaders = @{ Authorization = $headers.Authorization; "X-Atlassian-Token" = "no-check" }
    $body = @{ type = @{ id = "10001" };   # "Зависимость" (inward depends on outward); type ids stable, names are Cyrillic
               inwardIssue = @{ key = $c.key }; outwardIssue = @{ key = $c.relates } } | ConvertTo-Json -Depth 4
    $bytes = [Text.Encoding]::UTF8.GetBytes($body)
    try {
        Invoke-WebRequest -Uri "$base/rest/api/2/issueLink" -Method Post -Headers $linkHeaders `
            -ContentType "application/json; charset=utf-8" -Body $bytes -MaximumRedirection 0 | Out-Null
    } catch {
        # PS 5.1 throws "Object reference not set" on the empty 201 body even on SUCCESS.
        # Fall through to the read-back verdict below instead of reporting failure.
    }
    $links = Invoke-RestMethod -Uri "$base/rest/api/2/issue/$($c.key)?fields=issuelinks" -Headers $headers
    $hasLink = $false
    foreach ($l in $links.fields.issuelinks) {
        if ($l.outwardIssue -and $l.outwardIssue.key -eq $c.relates) { $hasLink = $true }
    }
    if ($hasLink) { Write-Output ("LINKED " + $c.key + " -> " + $c.relates) }
    else { Write-Output ("LINK MISSING (set manually in UI): " + $c.key + " <-> " + $c.relates) }
}
