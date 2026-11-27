# Opens XM MT4 and FTMO MT4 automatically every time you log in to Windows.
# No administrator rights needed. Run once: right-click this file > Run with PowerShell.
$xm   = "C:\Program Files (x86)\XM Global MT4\terminal.exe"
$ftmo = "C:\Program Files (x86)\FTMO Global Markets MT4 Terminal\terminal.exe"
$starter = Join-Path $PSScriptRoot "start_mt4s.ps1"
@"
Start-Sleep -Seconds 30
`$apps = @('$xm', '$ftmo')
foreach (`$a in `$apps) {
  `$running = Get-Process terminal -ErrorAction SilentlyContinue | Where-Object { `$_.Path -eq `$a }
  if (-not `$running) { Start-Process -FilePath `$a; Start-Sleep -Seconds 20 }
}
"@ | Set-Content -Path $starter -Encoding ASCII
$user = "$env:USERDOMAIN\$env:USERNAME"
$act  = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$starter`""
$trig = New-ScheduledTaskTrigger -AtLogOn -User $user
$set  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName "GoldBots - Open MT4 at logon" -Action $act -Trigger $trig -Settings $set -Force | Out-Null
Write-Host "Done: XM and FTMO MT4 will open automatically after you log in." -ForegroundColor Green
Read-Host "Press Enter to close"
