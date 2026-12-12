# ASCII-only: create Jira issue links from a UTF-8 spec file (ids/keys only).
# Usage:
#   $env:LINK_SPEC = 'C:/.../links.json'   # UTF-8 JSON array:
#     [ { "typeid": "<LINK_TYPE_ID>", "inward": "TLZ-<N>", "outward": "TLZ-<N>" } ]
#   powershell -NoProfile -ExecutionPolicy Bypass -File rest_link_issues.ps1
# Type ids: GET /rest/api/2/issueLinkType (standard ids 10001, 10000, 10002 can be used;
# take the id and wording of the needed type from that GET). Direction: inward gets the inward wording
# of the link type. Headers need X-Atlassian-Token: no-check; 201 is success even when
# PS reports an exception on the empty body - this script reports the code and never retries.
# Verify afterwards with GET /rest/api/2/issue/<KEY>?fields=issuelinks.
$ErrorActionPreference = "Stop"
$storeFile = $env:TLZ_TOKEN_STORE
$store = Get-Content -LiteralPath $storeFile -Raw | ConvertFrom-Json
$secure = ConvertTo-SecureString -String $store.JiraToken
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
$token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
$headers = @{ Authorization = "Bearer $token"; "X-Atlassian-Token" = "no-check" }
$base = $store.JiraUrl.TrimEnd('/')
$items = [IO.File]::ReadAllText($env:LINK_SPEC, [Text.Encoding]::UTF8) | ConvertFrom-Json
foreach ($it in $items) {
    $body = @{ type = @{ id = $it.typeid }; inwardIssue = @{ key = $it.inward }; outwardIssue = @{ key = $it.outward } } | ConvertTo-Json -Depth 4
    $bytes = [Text.Encoding]::UTF8.GetBytes($body)
    $code = 0
    try {
        Invoke-WebRequest -Uri "$base/rest/api/2/issueLink" -Method Post -Headers $headers `
            -ContentType "application/json; charset=utf-8" -Body $bytes -MaximumRedirection 0 -UseBasicParsing | Out-Null
        $code = 201
    } catch {
        $r = $_.Exception.Response
        if ($r) { $code = [int]$r.StatusCode } else { $code = -1 }
    }
    Write-Output ("LINK_POST " + $it.inward + " <-> " + $it.outward + " code=" + $code)
}
Write-Output "LINK_DONE"
