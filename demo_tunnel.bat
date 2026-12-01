@echo off
setlocal
set "ROOT=%~dp0"

echo ==================================================
echo  TariffFlow AI v4 - Cloudflare Quick Tunnel Demo
echo ==================================================

REM Find cloudflared executable
set "CF_EXE="
for /f "delims=" %%I in ('where cloudflared 2^>nul') do if not defined CF_EXE set "CF_EXE=%%I"
if not defined CF_EXE if exist "%ProgramFiles%\cloudflared\cloudflared.exe" set "CF_EXE=%ProgramFiles%\cloudflared\cloudflared.exe"
if not defined CF_EXE if exist "%ProgramFiles(x86)%\cloudflared\cloudflared.exe" set "CF_EXE=%ProgramFiles(x86)%\cloudflared\cloudflared.exe"
if not defined CF_EXE if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\cloudflared.exe" set "CF_EXE=%LOCALAPPDATA%\Microsoft\WinGet\Links\cloudflared.exe"

if not defined CF_EXE (
    echo [Error] cloudflared not found. Install with:
    echo   winget install --id Cloudflare.cloudflared --accept-source-agreements --accept-package-agreements
    exit /b 1
)

REM Ensure local servers are running before opening the tunnel
powershell -NoProfile -Command "try { if ((Invoke-WebRequest -Uri 'http://127.0.0.1:5173' -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200) { exit 0 } } catch {}; exit 1"
if errorlevel 1 (
    echo Local servers are not running yet. Launching local.bat in a dedicated rolling-log window...
    start "TariffFlow Local Stack" cmd /k call "%ROOT%local.bat" --no-open
    powershell -NoProfile -Command "for($i=0;$i -lt 45;$i++){ try{ if((Invoke-WebRequest -Uri 'http://127.0.0.1:5173' -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200){ exit 0 } }catch{}; Start-Sleep -Seconds 1 }"
)

echo.
echo Starting Quick Tunnel to http://127.0.0.1:5173 ...
echo Note: Use email/password demo login (demo@example.com / Demo@123) on the public URL.
echo Press Ctrl+C to stop the tunnel.
echo.

"%CF_EXE%" tunnel --url http://127.0.0.1:5173 --no-autoupdate
endlocal
