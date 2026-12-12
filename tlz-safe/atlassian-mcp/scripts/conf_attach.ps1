# Attach a file to a Confluence page: POST /rest/api/content/{id}/child/attachment (legacy endpoint; /attachments gives 404 on this server).
# ASCII-only. protected-token decode identical to conf_api.ps1 (hex -> bytes -> Unprotect, plaintext UTF-16LE).
# Multipart via curl.exe WITHOUT manual Content-Type (else 415).
# Env: CONF_PAGE_ID, CONF_FILE (ASCII path!), CONF_NAME (filename on page, latin, meaningful), CONF_OUT (response file).
# Re-set ALL CONF_* env before each run — leftovers from a previous call leak into this one.
$ErrorActionPreference = 'Stop'
$store = Get-Content -Raw $env:TLZ_TOKEN_STORE | ConvertFrom-Json
$hex = $store.ConfluenceToken
$bytes = New-Object byte[] ($hex.Length / 2)
for ($i = 0; $i -lt $bytes.Length; $i++) { $bytes[$i] = [Convert]::ToByte($hex.Substring($i*2, 2), 16) }
Add-Type -AssemblyName System.Security
$plain = [System.Text.Encoding]::Unicode.GetString(
  [System.Security.Cryptography.ProtectedData]::Unprotect($bytes, $null, [System.Security.Cryptography.DataProtectionScope]::CurrentUser))
$plain = $plain.Trim()
$confUrl = ($store.ConfluenceUrl).TrimEnd('/')
$uri = "$confUrl/rest/api/content/$env:CONF_PAGE_ID/child/attachment"
$cargs = @('-s', '-S', '-X', 'POST',
  '-H', "Authorization: Bearer $plain",
  '-H', 'X-Atlassian-Token: no-check',
  '-F', "file=@$env:CONF_FILE;filename=$env:CONF_NAME",
  '-o', $env:CONF_OUT, '-w', 'HTTP_STATUS:%{http_code}', $uri)
$raw = (& curl.exe @cargs 2>&1 | Out-String)
$m = [regex]::Match($raw, 'HTTP_STATUS:(\d+)')
Write-Output ("STATUS:" + $m.Groups[1].Value)
