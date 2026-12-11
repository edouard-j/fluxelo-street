# Discovery 12 - un serveur statique PowerShell 5.1 pur (HttpListener) sur 127.0.0.1 est-il possible sans admin ni Python ?
param([int]$Port = 8765, [string]$Root = (Join-Path $PSScriptRoot '..\..\cache'))
$mime = @{ '.html'='text/html; charset=utf-8'; '.js'='text/javascript; charset=utf-8'; '.json'='application/json'; '.css'='text/css'; '.jpg'='image/jpeg'; '.png'='image/png'; '.svg'='image/svg+xml' }
$l = New-Object System.Net.HttpListener
$l.Prefixes.Add("http://127.0.0.1:$Port/")
try { $l.Start() } catch { Write-Output "START_FAILED: $($_.Exception.Message)"; exit 2 }
Write-Output "LISTENING 127.0.0.1:$Port root=$Root"
$ctx = $l.GetContext()
$rel = $ctx.Request.Url.LocalPath.TrimStart('/'); if ($rel -eq '') { $rel = 'index.html' }
$f = Join-Path $Root $rel
if (Test-Path $f -PathType Leaf) {
  $b = [IO.File]::ReadAllBytes($f); $ext = [IO.Path]::GetExtension($f).ToLower()
  $ctx.Response.ContentType = $(if ($mime.ContainsKey($ext)) { $mime[$ext] } else { 'application/octet-stream' })
  $ctx.Response.OutputStream.Write($b, 0, $b.Length)
} else { $ctx.Response.StatusCode = 404 }
$ctx.Response.Close(); $l.Stop(); Write-Output "SERVED $rel and stopped"
