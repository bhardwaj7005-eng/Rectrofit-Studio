# RECTROFIT Cloud - server setup (Windows Server / Windows 10-11 VPS). Run ONCE, as Administrator:
#   right-click 1_SETUP_SERVER.bat -> Run as administrator
# What it does: checks Python, gets Caddy (free HTTPS web server, automatic Let's Encrypt certificate),
# writes the start files, auto-start at boot (Task Scheduler, runs even when nobody is logged in),
# daily database backup, Windows Firewall rules for 80 + 443. The portal itself listens only on 127.0.0.1:8800.
# -DryRun = only writes the files (no download / tasks / firewall) - used for testing.
param([string]$Domain = "", [string]$Email = "", [switch]$DryRun)
$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
function Say([string]$m, [string]$c = 'Gray') { Write-Host $m -ForegroundColor $c }
function Fail([string]$m) { Write-Host "`nSTOPPED: $m`n" -ForegroundColor Red; exit 1 }

Say "`n=== RECTROFIT Cloud - server setup ===" Cyan
if (-not (Test-Path (Join-Path $Root 'portal\server.py'))) { Fail "portal\server.py not found - run this from the unzipped RECTROFIT_Cloud_Server folder." }
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin -and -not $DryRun) { Fail "Run as Administrator (right-click 1_SETUP_SERVER.bat -> Run as administrator)." }
if ($Root -match '\s') { Say "Note: the folder path has a space ($Root). It works, but C:\RECTROFIT_Cloud_Server is simpler." Yellow }
if (Test-Path (Join-Path $Root '_FW_SIGN_KEY')) { Fail "_FW_SIGN_KEY folder found here. The firmware SIGNING KEY must never be on the server - move it back to the office PC, then run setup again." }

# ---- 1. domain ----
$cfgFile = Join-Path $Root 'settings.json'
$old = $null; if (Test-Path $cfgFile) { try { $old = Get-Content $cfgFile -Raw | ConvertFrom-Json } catch { $old = $null } }
if (-not $Domain -and $old -and $old.domain) { $Domain = $old.domain; Say "Domain from last setup: $Domain" }
if (-not $Domain) { $Domain = Read-Host "Portal domain name (e.g. cloud.yourcompany.com)" }
$Domain = $Domain.Trim().ToLower() -replace '^https?://', '' -replace '/.*$', ''
if ($Domain -notmatch '^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$') { Fail "'$Domain' is not a domain name. Use a name like cloud.yourcompany.com (an IP address does not get a certificate)." }
if (-not $Email -and $old -and $old.email) { $Email = $old.email }
if (-not $Email -and -not $DryRun) { $Email = (Read-Host "Email for certificate notices (Enter = skip)").Trim() }
if ($Email -and $Email -notmatch '^[^@\s]+@[^@\s]+\.[^@\s]+$') { Fail "'$Email' is not an email address." }

# ---- 2. Python ----
function Find-Python {
  $c = @()
  $pyl = Get-Command py -ErrorAction SilentlyContinue
  if ($pyl) { $c += ,@($pyl.Source, '-3') }
  foreach ($n in 'python', 'python3') { $x = Get-Command $n -ErrorAction SilentlyContinue; if ($x -and $x.Source -notmatch 'WindowsApps') { $c += ,@($x.Source) } }
  foreach ($e in $c) {
    try {
      $a = @($e | Select-Object -Skip 1) + @('-c', 'import sys;print(sys.executable);print(sys.version_info[0]*100+sys.version_info[1])')
      $o = @(& $e[0] @a 2>$null)
      if ($LASTEXITCODE -eq 0 -and $o.Count -ge 2 -and [int]$o[1] -ge 310 -and $o[0] -notmatch 'WindowsApps') { return $o[0].Trim() }
    } catch {}
  }
  return $null
}
$py = Find-Python
if (-not $py) { Fail "Python 3.10 or newer not found. Install it from python.org (tick 'Add python.exe to PATH' and 'Install for all users'), close this window, run setup again." }
Say "Python: $py" Green

# ---- 3. folders + Caddy ----
foreach ($d in 'caddy', 'data', 'logs', 'backups') { New-Item -ItemType Directory -Force (Join-Path $Root $d) | Out-Null }
$caddy = Join-Path $Root 'caddy\caddy.exe'
if (-not (Test-Path $caddy)) {
  if ($DryRun) { Say "(dry run) Caddy would be downloaded from caddyserver.com" Yellow }
  else {
    Say "Downloading Caddy (HTTPS web server) from caddyserver.com ..."
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    try { Invoke-WebRequest -UseBasicParsing -Uri 'https://caddyserver.com/api/download?os=windows&arch=amd64' -OutFile "$caddy.part" }
    catch { Fail "Caddy download failed ($($_.Exception.Message)). Download caddy_windows_amd64.exe yourself from https://caddyserver.com/download, rename it to caddy.exe, put it in $Root\caddy\, run setup again." }
    Move-Item "$caddy.part" $caddy -Force
  }
}
if (Test-Path $caddy) { $cv = (& $caddy version 2>$null | Select-Object -First 1); Say "Caddy: $cv" Green }

# ---- 4. config + start files ----
$cf = @('# RECTROFIT Cloud - HTTPS in front of the portal (written by SETUP_SERVER.ps1 - run setup again to change)')
if ($Email) { $cf += '{', "`temail $Email", '}', '' }
$cf += "$Domain {", "`tencode gzip", "`treverse_proxy 127.0.0.1:8800", '}'
Set-Content -Path (Join-Path $Root 'caddy\Caddyfile') -Value $cf -Encoding ascii

$rp = @(
  '@echo off',
  'rem RECTROFIT Cloud portal - started at boot by Task Scheduler (\RECTROFIT\RECTROFIT Portal). Written by SETUP_SERVER.ps1',
  'cd /d "%~dp0portal"',
  'set RF_HOST=127.0.0.1',
  'set RF_PORT=8800',
  'set RF_SECURE=1',
  'set RF_TRUST_PROXY=1',
  'set RF_DB=%~dp0data\cloud.db',
  'set PYTHONIOENCODING=utf-8',
  ':loop',
  'echo [%date% %time%] portal start>> "%~dp0logs\portal.log"',
  """$py"" -u ""%~dp0portal\server.py"" >> ""%~dp0logs\portal.log"" 2>&1",
  'echo [%date% %time%] portal stopped (exit %errorlevel%) - restart in 10 s>> "%~dp0logs\portal.log"',
  'ping -n 11 127.0.0.1 >nul',
  'goto loop')
Set-Content -Path (Join-Path $Root 'run_portal.cmd') -Value $rp -Encoding ascii
$rc = @(
  '@echo off',
  'rem RECTROFIT Cloud HTTPS (Caddy) - started at boot by Task Scheduler (\RECTROFIT\RECTROFIT HTTPS). Written by SETUP_SERVER.ps1',
  'cd /d "%~dp0caddy"',
  'set XDG_DATA_HOME=%~dp0caddy\data',
  'set XDG_CONFIG_HOME=%~dp0caddy\config',
  ':loop',
  'echo [%date% %time%] caddy start>> "%~dp0logs\caddy.log"',
  '"%~dp0caddy\caddy.exe" run --config "%~dp0caddy\Caddyfile" --adapter caddyfile >> "%~dp0logs\caddy.log" 2>&1',
  'ping -n 11 127.0.0.1 >nul',
  'goto loop')
Set-Content -Path (Join-Path $Root 'run_caddy.cmd') -Value $rc -Encoding ascii
$rb = @('@echo off', 'rem RECTROFIT Cloud - daily database backup (Task Scheduler \RECTROFIT\RECTROFIT Backup). Written by SETUP_SERVER.ps1',
  """$py"" ""%~dp0backup_db.py"" >> ""%~dp0logs\backup.log"" 2>&1")
Set-Content -Path (Join-Path $Root 'run_backup.cmd') -Value $rb -Encoding ascii
@{ domain = $Domain; email = $Email; python = $py; set_at = (Get-Date -Format 'yyyy-MM-dd HH:mm') } | ConvertTo-Json | Set-Content -Path $cfgFile -Encoding utf8
Say "Files written: caddy\Caddyfile, run_portal.cmd, run_caddy.cmd, run_backup.cmd, settings.json" Green
if (Test-Path $caddy) {
  $v = & $caddy validate --config (Join-Path $Root 'caddy\Caddyfile') --adapter caddyfile 2>&1
  if ($LASTEXITCODE -ne 0) { Fail "Caddyfile check failed:`n$($v | Select-Object -Last 5 | Out-String)" }
}
if ($DryRun) { Say "`n(dry run) stop here - no tasks, firewall or start." Yellow; exit 0 }

# ---- 5. ports 80 / 443 free? ----
foreach ($p in 80, 443) {
  $l = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($l) { $pn = (Get-Process -Id $l.OwningProcess -ErrorAction SilentlyContinue).ProcessName; if ($pn -ne 'caddy') { Fail "Port $p is already used by '$pn' (IIS / another web server?). Stop it (or remove the IIS role), then run setup again." } }
}

# ---- 6. firewall ----
foreach ($p in 80, 443) {
  $n = "RECTROFIT HTTPS port $p"
  if (-not (Get-NetFirewallRule -DisplayName $n -ErrorAction SilentlyContinue)) { New-NetFirewallRule -DisplayName $n -Direction Inbound -Protocol TCP -LocalPort $p -Action Allow | Out-Null }
}
Say "Windows Firewall: TCP 80 + 443 open (also open them in the VPS provider's control panel)." Green

# ---- 7. auto-start tasks ----
$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Seconds 0) -MultipleInstances IgnoreNew -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1)
$pr = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
function Set-RfTask([string]$name, [string]$cmd, $trigger) {
  $act = New-ScheduledTaskAction -Execute (Join-Path $Root $cmd) -WorkingDirectory $Root
  Register-ScheduledTask -TaskPath '\RECTROFIT\' -TaskName $name -Action $act -Trigger $trigger -Settings $set -Principal $pr -Force | Out-Null
}
& (Join-Path $Root 'STOP.ps1') | Out-Null
Set-RfTask 'RECTROFIT Portal' 'run_portal.cmd' (New-ScheduledTaskTrigger -AtStartup)
Set-RfTask 'RECTROFIT HTTPS' 'run_caddy.cmd' (New-ScheduledTaskTrigger -AtStartup)
Set-RfTask 'RECTROFIT Backup' 'run_backup.cmd' (New-ScheduledTaskTrigger -Daily -At '02:30')
Say "Task Scheduler: RECTROFIT Portal + RECTROFIT HTTPS (at boot), RECTROFIT Backup (daily 02:30)." Green

# ---- 8. start + check ----
$fresh = -not (Test-Path (Join-Path $Root 'data\cloud.db'))
Start-ScheduledTask -TaskPath '\RECTROFIT\' -TaskName 'RECTROFIT Portal'
Start-ScheduledTask -TaskPath '\RECTROFIT\' -TaskName 'RECTROFIT HTTPS'
$up = $false
for ($i = 0; $i -lt 30 -and -not $up; $i++) { Start-Sleep 1; try { Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8800/api/me' -TimeoutSec 3 | Out-Null; $up = $true } catch { if ($_.Exception.Response) { $up = $true } } }
if ($up) { Say "Portal: running on 127.0.0.1:8800" Green } else { Say "Portal did not answer yet - see logs\portal.log" Red }
try { $ips = (Resolve-DnsName $Domain -Type A -ErrorAction Stop | Where-Object { $_.IPAddress }).IPAddress -join ', '; Say "DNS: $Domain -> $ips (must be THIS server's public IP)" } catch { Say "DNS: $Domain does not resolve yet - create the A record (domain -> this server's public IP). HTTPS starts by itself once it resolves." Yellow }
$https = $false
Say "Waiting for the HTTPS certificate (up to 90 s) ..."
for ($i = 0; $i -lt 18 -and -not $https; $i++) { Start-Sleep 5; try { Invoke-WebRequest -UseBasicParsing "https://$Domain/api/me" -TimeoutSec 8 | Out-Null; $https = $true } catch { if ($_.Exception.Response) { $https = $true } } }
if ($https) { Say "HTTPS: https://$Domain works" Green } else { Say "HTTPS not ready yet - normal if DNS is new or ports 80/443 are closed in the VPS panel. Check later with 3_STATUS.bat (logs\caddy.log shows the reason)." Yellow }

Say "`n=== Setup done ===" Cyan
if ($fresh) {
  Say "This is a FRESH portal (no data yet)." Yellow
  Say "  Moving from the office PC? Do NOT log in / create an admin here first:"
  Say "  on the office PC run EXPORT_DATA_FOR_SERVER.bat, copy the RECTROFIT_DATA_....zip here, drag it onto 4_IMPORT_DATA.bat."
}
Say "Open: https://$Domain"
Say "Then point each board to it (Studio -> Cloud -> Portal URL = https://$Domain) - see DEPLOY_GUIDE.txt step 6."
