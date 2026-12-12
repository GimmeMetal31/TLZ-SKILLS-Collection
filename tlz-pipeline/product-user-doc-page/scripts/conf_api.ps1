# Confluence REST via curl.exe (raw bytes both ways; avoids PS 5.1 Invoke-WebRequest UTF-8 mangling).
# ASCII-only. Single curl invocation per run.
# Env: CONF_PATH (api path after /rest/api), CONF_METHOD (GET/PUT/POST/DELETE),
#      CONF_BODY_FILE (utf-8 body file), CONF_OUT (output file), CONF_EXTRA (raw extra curl args).
# Returns STATUS:<code> and LEN:<bytes>.
$ErrorActionPreference = 'Stop'
$store = Get-Content -Raw $env:TLZ_TOKEN_STORE | ConvertFrom-Json
$hex = $store.ConfluenceToken
$bytes = New-Object byte[] ($hex.Length / 2)
for ($i = 0; $i -lt $bytes.Length; $i++) { $bytes[$i] = [Convert]::ToByte($hex.Substring($i*2, 2), 16) }
Add-Type -AssemblyName System.Security
# blob plaintext is UTF-16LE (UTF8-decode left embedded NULs and truncated argv at first NUL)
$plain = [System.Text.Encoding]::Unicode.GetString(
  [System.Security.Cryptography.ProtectedData]::Unprotect($bytes, $null, [System.Security.Cryptography.DataProtectionScope]::CurrentUser))
$plain = $plain.Trim()
$confUrl = ($store.ConfluenceUrl).TrimEnd('/')
$method = if ($env:CONF_METHOD) { $env:CONF_METHOD } else { 'GET' }
$uri = "$confUrl/rest/api/$env:CONF_PATH"
$cargs = @('-s', '-S', '-X', $method, '-H', "Authorization: Bearer $plain",
  '-H', 'Content-Type: application/json; charset=utf-8',
  '-H', 'X-Atlassian-Token: no-check')
if ($env:CONF_BODY_FILE) { $cargs += @('--data-binary', "@$env:CONF_BODY_FILE") }
if ($env:CONF_EXTRA) { $cargs += ($env:CONF_EXTRA -split ' ') }
$cargs += @('-o', $env:CONF_OUT, '-w', 'HTTP_STATUS:%{http_code}', $uri)
$raw = (& curl.exe @cargs 2>&1 | Out-String)
$m = [regex]::Match($raw, 'HTTP_STATUS:(\d+)')
$out = [IO.File]::ReadAllText($env:CONF_OUT, [Text.Encoding]::UTF8)
Write-Output ("STATUS:" + $m.Groups[1].Value)
Write-Output ("LEN:" + $out.Length)
