# RECTROFIT Cloud - stop the portal (+ HTTPS). -PortalOnly = only the portal (HTTPS keeps running).
param([switch]$PortalOnly)
$Root = $PSScriptRoot
$names = @('RECTROFIT Portal'); if (-not $PortalOnly) { $names += 'RECTROFIT HTTPS' }
foreach ($t in $names) { try { Stop-ScheduledTask -TaskPath '\RECTROFIT\' -TaskName $t -ErrorAction Stop } catch {} }
$pat = @("*$Root\run_portal.cmd*", "*$Root\portal\server.py*")
if (-not $PortalOnly) { $pat += @("*$Root\run_caddy.cmd*", "*$Root\caddy\caddy.exe*") }
$n = 0
Get-CimInstance Win32_Process | Where-Object { $cl = $_.CommandLine; $cl -and ($pat | Where-Object { $cl -like $_ }) } | ForEach-Object {
  try { Stop-Process -Id $_.ProcessId -Force -ErrorAction Stop; $n++ } catch {}
}
Write-Host ("Stopped " + ($(if ($PortalOnly) { 'portal' } else { 'portal + HTTPS' })) + " ($n process(es)).")
