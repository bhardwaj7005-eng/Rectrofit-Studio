# RECTROFIT Cloud - status: tasks, ports, portal, HTTPS, last backup, last log lines.
$Root = $PSScriptRoot
function Say([string]$m, [string]$c = 'Gray') { Write-Host $m -ForegroundColor $c }
$cfg = $null; try { $cfg = Get-Content (Join-Path $Root 'settings.json') -Raw | ConvertFrom-Json } catch {}
Say "`n=== RECTROFIT Cloud - status ($(Get-Date -Format 'dd-MM-yyyy HH:mm')) ===" Cyan
foreach ($t in 'RECTROFIT Portal', 'RECTROFIT HTTPS', 'RECTROFIT Backup') {
  $x = Get-ScheduledTask -TaskPath '\RECTROFIT\' -TaskName $t -ErrorAction SilentlyContinue
  if ($x) { $i = $x | Get-ScheduledTaskInfo; Say ("{0,-18} {1,-8} last run {2}" -f $t, $x.State, $i.LastRunTime) $(if ($x.State -eq 'Running' -or $t -eq 'RECTROFIT Backup') { 'Green' } else { 'Yellow' }) }
  else { Say "$t : not set up (run 1_SETUP_SERVER.bat as administrator)" Red }
}
foreach ($p in 8800, 80, 443) {
  $l = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($l) { Say ("port {0,-5} listening ({1})" -f $p, (Get-Process -Id $l.OwningProcess -ErrorAction SilentlyContinue).ProcessName) Green } else { Say "port $p  NOT listening" Red }
}
try { $r = Invoke-RestMethod 'http://127.0.0.1:8800/api/me' -TimeoutSec 4; Say "Portal: OK, version $($r.version)$(if ($r.setup) { '  (FRESH - no super admin yet)' })" Green } catch { Say "Portal: no answer on 127.0.0.1:8800" Red }
if ($cfg -and $cfg.domain) {
  try { Invoke-WebRequest -UseBasicParsing "https://$($cfg.domain)/api/me" -TimeoutSec 8 | Out-Null; Say "HTTPS: https://$($cfg.domain) OK" Green }
  catch { if ($_.Exception.Response) { Say "HTTPS: https://$($cfg.domain) OK" Green } else { Say "HTTPS: https://$($cfg.domain) NOT reachable from here - $($_.Exception.Message)" Red } }
}
$b = Get-ChildItem (Join-Path $Root 'backups') -Filter 'cloud_*.db' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($b) { Say "Last backup: $($b.Name) ($([math]::Round($b.Length / 1KB)) KB)" } else { Say "Last backup: none yet" Yellow }
$dr = Get-PSDrive -Name ($Root.Substring(0, 1)) -ErrorAction SilentlyContinue; if ($dr) { Say ("Disk free: {0:N1} GB" -f ($dr.Free / 1GB)) }
foreach ($lf in 'portal.log', 'caddy.log') {
  $f = Join-Path $Root "logs\$lf"
  if (Test-Path $f) { Say "`n--- last lines of logs\$lf ---" Cyan; Get-Content $f -Tail 6 | ForEach-Object { Say ("  " + ($_ -replace '(?i)(password|key|token)=\S+', '$1=***')) } }
}
