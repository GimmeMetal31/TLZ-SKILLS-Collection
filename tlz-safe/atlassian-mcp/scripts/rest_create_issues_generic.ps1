# Batch-create Jira issues in ANY project via REST + attach files via curl.
# ASCII-only: all Cyrillic lives in manifest/desc UTF-8 files (PS 5.1 cp1251 pitfall).
# Generalizes rest_create_issues.ps1 (TLZ-hardcoded: project/assignee/versions): here
# project, issuetype ID and assignee come from the manifest; NO versions are set -
# outside TLZ versions are optional, deliver them later via rest_edit_issue.ps1 if asked.
#
# Usage (PowerShell):
#   $env:JIRA_MANIFEST = 'C:/.../manifest.json'   # UTF-8 JSON array:
#     [ { "project": "<PROJ>", "summary": ...,
#         "type_id": "3",                        # id from GET /rest/api/2/issue/createmeta/<PROJ>/issuetypes
#         "assignee": "<username>",              # username from user/search, see SKILL.md
#         "descfile": "C:/.../desc.txt",
#         "attach": [ "C:/.../file.xlsx" ] },    # optional; ASCII paths only
#       ... ]
#   $env:JIRA_RESULT     = 'C:/.../created.json'  # UTF-8 out: created keys
#   $env:JIRA_RESULT_DIR = 'C:/...'               # dir for per-attachment curl response files
#   powershell -NoProfile -ExecutionPolicy Bypass -File rest_create_issues_generic.ps1
#
# Rules encoded here (do not violate):
#   - Create by issuetype ID, minimal body; versions/epic fields hang the create.
#   - Body = UTF-8 bytes + "application/json; charset=utf-8" (else 400).
#   - Attachments: curl.exe multipart + X-Atlassian-Token: no-check; a Cyrillic path in
#     -F breaks curl transport - copy files to an ASCII scratch path first. The response
#     is a JSON array with attachment id/filename - verify from the response file, not
#     the exit code.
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
$manifest = [IO.File]::ReadAllText($env:JIRA_MANIFEST, [Text.Encoding]::UTF8) | ConvertFrom-Json
$created = @()
foreach ($t in $manifest) {
    $desc = [IO.File]::ReadAllText($t.descfile, [Text.Encoding]::UTF8)
    $f = @{
        project     = @{ key = $t.project }
        summary     = $t.summary
        issuetype   = @{ id = $t.type_id }
        description = $desc
        priority    = @{ name = "Medium" }
        labels      = @("<project-label>")
        assignee    = @{ name = $t.assignee }
    }
    $body = @{ fields = $f } | ConvertTo-Json -Depth 6
    $bytes = [Text.Encoding]::UTF8.GetBytes($body)
    try {
        $r = Invoke-RestMethod -Uri "$base/rest/api/2/issue" -Method Post `
            -Headers $headers -ContentType "application/json; charset=utf-8" -Body $bytes
        $key = $r.key
        Write-Output ("CREATED " + $key)
        $created += @{ key = $key }
        foreach ($a in $t.attach) {
            if (-not $a) { continue }
            $attOut = Join-Path $env:JIRA_RESULT_DIR ($key + "_" + [IO.Path]::GetFileName($a) + ".json")
            & curl.exe -s -X POST -H "Authorization: Bearer $token" -H "X-Atlassian-Token: no-check" `
                -F ("file=@" + $a) -o $attOut ("$base/rest/api/2/issue/" + $key + "/attachments")
            Write-Output ("ATTACH_POST done: " + [IO.Path]::GetFileName($a) + " -> " + $attOut)
        }
    } catch {
        $rr = $_.Exception.Response
        $code = if ($rr) { [int]$rr.StatusCode } else { 0 }
        $detail = ""
        try { $sr = New-Object IO.StreamReader($rr.GetResponseStream()); $detail = $sr.ReadToEnd() } catch {}
        Write-Output ("FAILED HTTP " + $code + " :: " + $detail)
    }
}
[IO.File]::WriteAllText($env:JIRA_RESULT, ($created | ConvertTo-Json), [Text.Encoding]::UTF8)
Write-Output "ALL_DONE"
