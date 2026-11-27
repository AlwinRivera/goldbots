# Saves your Telegram bot details where all GoldBots EAs (XM and FTMO MT4) can read them,
# then sends a test message. Run once: right-click > Run with PowerShell. No admin needed.
$dir = Join-Path $env:APPDATA "MetaQuotes\Terminal\Common\Files"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
Write-Host "Use the SAME Telegram bot token and chat ID as your GitHub secrets TG_TOKEN and TG_CHAT_ID." -ForegroundColor Cyan
$token = (Read-Host "Telegram bot token (from @BotFather)").Trim()
$chat  = (Read-Host "Telegram chat ID").Trim()
$file = Join-Path $dir "goldbots_notify.ini"
"TG_TOKEN=$token`r`nTG_CHAT_ID=$chat`r`n" | Set-Content -Path $file -Encoding ASCII -NoNewline
Write-Host "Saved: $file" -ForegroundColor Green
try {
  $r = Invoke-RestMethod -Method Post -Uri "https://api.telegram.org/bot$token/sendMessage" -Body @{ chat_id = $chat; text = "GoldBots: Telegram alerts are connected." }
  if ($r.ok) { Write-Host "Test message sent. Check Telegram." -ForegroundColor Green }
} catch { Write-Host "Test message FAILED: $($_.Exception.Message). Check the token and chat ID, then run this again." -ForegroundColor Red }
Read-Host "Press Enter to close"
