# REST read of Jira issue fields (TLZ) - read-back for fields mcp-atlassian does not
# return (fixVersions/versions, epic link, etc.) or arbitrary REST GET paths.
# Token from the same local protected store; never printed.
#
# Usage:
#   $env:TLZ_ISSUE  = 'TLZ-<N>'                                # required unless TLZ_REST_PATH set
#   $env:TLZ_FIELDS = 'versions,fixVersions'                  # optional (default: versions,fixVersions)
#   $env:TLZ_REST_PATH = 'search/jql?jql=...'                 # optional: raw GET path instead of issue read
#   $env:TLZ_OUT    = 'C:\...\out.json'                       # required: UTF-8 output file (read it via read_file)
#
# Output file contains: {"fixVersions": [...], "versions": [...]} for issue reads
# or the raw API-2 JSON for TLZ_REST_PATH reads (single object or array).
$ErrorActionPreference = "Stop"
$storeFile = $env:TLZ_TOKEN_STORE
$store = Get-Content -LiteralPath $storeFile -Raw | ConvertFrom-Json
$secure = ConvertTo-SecureString -String $store.JiraToken
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
$token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
$headers = @{ Authorization = "Bearer $token" }
$base = $store.JiraUrl.TrimEnd('/')

if (-not $env:TLZ_OUT) { Write-Output "TLZ_OUT is required"; exit 1 }

if ($env:TLZ_REST_PATH) {
    $resp = Invoke-RestMethod -Uri "$base/rest/api/2/$($env:TLZ_REST_PATH)" -Headers $headers
    $out = $resp | ConvertTo-Json -Depth 12
} else {
    if (-not $env:TLZ_ISSUE) { Write-Output "TLZ_ISSUE is required (or TLZ_REST_PATH)"; exit 1 }
    $fields = if ($env:TLZ_FIELDS) { $env:TLZ_FIELDS } else { "versions,fixVersions" }
    $r = Invoke-RestMethod -Uri "$base/rest/api/2/issue/$($env:TLZ_ISSUE)?fields=$fields" -Headers $headers
    $out = $r.fields | ConvertTo-Json -Depth 12
}
[IO.File]::WriteAllText($env:TLZ_OUT, $out, [Text.Encoding]::UTF8)
Write-Output "WROTE: $env:TLZ_OUT"
