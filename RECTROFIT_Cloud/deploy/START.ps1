# RECTROFIT Cloud - start the portal + HTTPS (the same tasks that start at boot).
$ok = $true
foreach ($t in 'RECTROFIT Portal', 'RECTROFIT HTTPS') {
  try { Start-ScheduledTask -TaskPath '\RECTROFIT\' -TaskName $t -ErrorAction Stop; Write-Host "Started: $t" -ForegroundColor Green }
  catch { $ok = $false; Write-Host "Task '$t' not found - run 1_SETUP_SERVER.bat (as administrator) first." -ForegroundColor Red }
}
if ($ok) { Write-Host "Check in ~10 s with 3_STATUS.bat" }
