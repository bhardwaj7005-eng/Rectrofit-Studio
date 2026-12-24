# RECTROFIT Cloud - bring the data from the office PC onto this server.
# Input: RECTROFIT_DATA_<time>.zip made on the office PC by EXPORT_DATA_FOR_SERVER.bat (database + firmware files).
# Drag the zip onto 4_IMPORT_DATA.bat. The data already on this server is first copied to backups\before_import_<time>\.
param([string]$Zip = "", [switch]$NoRestart)
$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
function Fail([string]$m) { Write-Host "`nSTOPPED: $m`n" -ForegroundColor Red; exit 1 }
if (-not $Zip) { $Zip = (Read-Host "Path of the RECTROFIT_DATA_....zip").Trim('" ') }
if (-not (Test-Path $Zip -PathType Leaf)) { Fail "File not found: $Zip" }
$tmp = Join-Path $env:TEMP ("rf_import_" + [guid]::NewGuid().ToString('N'))
Expand-Archive -Path $Zip -DestinationPath $tmp -Force
$db = Join-Path $tmp 'cloud.db'
if (-not (Test-Path $db)) { Remove-Item $tmp -Recurse -Force; Fail "cloud.db is not in this zip - use the zip from EXPORT_DATA_FOR_SERVER.bat." }
$hdr = [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($db)[0..15])
if ($hdr -ne "SQLite format 3`0") { Remove-Item $tmp -Recurse -Force; Fail "cloud.db in the zip is not a database." }
if (Test-Path (Join-Path $tmp 'MANIFEST.txt')) { Write-Host "`n--- MANIFEST ---"; Get-Content (Join-Path $tmp 'MANIFEST.txt') | ForEach-Object { Write-Host "  $_" } }

& (Join-Path $Root 'STOP.ps1') -PortalOnly
Start-Sleep 1
$data = Join-Path $Root 'data'; New-Item -ItemType Directory -Force $data, (Join-Path $data 'fw') | Out-Null
$ts = Get-Date -Format 'yyyyMMdd_HHmmss'; $bk = Join-Path $Root "backups\before_import_$ts"
if (Get-ChildItem $data -Recurse -File -ErrorAction SilentlyContinue) { New-Item -ItemType Directory -Force $bk | Out-Null; Copy-Item (Join-Path $data '*') $bk -Recurse -Force; Write-Host "Old server data saved: backups\before_import_$ts" }
foreach ($s in '', '-wal', '-shm', '-journal') { $f = Join-Path $data "cloud.db$s"; if (Test-Path $f) { Remove-Item $f -Force } }   # old WAL must go, else the new DB breaks
Copy-Item $db (Join-Path $data 'cloud.db') -Force
$fw = Join-Path $tmp 'fw'
if (Test-Path $fw) { Copy-Item (Join-Path $fw '*') (Join-Path $data 'fw') -Recurse -Force }
$n = @(Get-ChildItem (Join-Path $data 'fw') -Recurse -File -ErrorAction SilentlyContinue).Count
Remove-Item $tmp -Recurse -Force
Write-Host "Imported: data\cloud.db + $n firmware file(s)." -ForegroundColor Green
if ($NoRestart) { Write-Host "(not started: -NoRestart)"; exit 0 }
try { Start-ScheduledTask -TaskPath '\RECTROFIT\' -TaskName 'RECTROFIT Portal' -ErrorAction Stop; Write-Host "Portal started again. Log in with the SAME login ID / password as on the office PC." -ForegroundColor Green }
catch { Write-Host "Portal task not found - run 1_SETUP_SERVER.bat (as administrator)." -ForegroundColor Yellow }
Write-Host "IMPORTANT: delete the RECTROFIT_DATA zip now (it holds all portal data) and close the old portal on the office PC." -ForegroundColor Yellow
