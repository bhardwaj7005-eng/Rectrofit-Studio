# RECTROFIT Cloud - database backup now (same as the daily 02:30 task).
$Root = $PSScriptRoot
$cfg = $null; try { $cfg = Get-Content (Join-Path $Root 'settings.json') -Raw | ConvertFrom-Json } catch {}
if (-not $cfg -or -not $cfg.python) { Write-Host "settings.json missing - run 1_SETUP_SERVER.bat (as administrator) first." -ForegroundColor Red; exit 1 }
$env:RF_DB = Join-Path $Root 'data\cloud.db'
& $cfg.python (Join-Path $Root 'backup_db.py')
