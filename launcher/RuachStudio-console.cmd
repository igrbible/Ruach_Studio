@echo off
rem HERESY 2649 (the native Windows port): Ruach Studio on Windows, no WSL. The first start installs (launcher\install.ps1: uv, Python 3.12,
rem the Studio's packages, the models a song needs), every start runs the lab and the engine, each in its own window, and opens the Studio.
rem ASCII only on purpose: cmd reads a .cmd in the console's code page (866 or 1251 on a Russian Windows), never in UTF-8.
rem HERESY 2998: the console in UTF-8 first (code page 65001), so what the Studio's Python, uv and the engine print in UTF-8 reads right here.
chcp 65001 >nul
setlocal
rem HERESY 3593: this file lay beside RuachStudio.exe as RuachStudio.cmd, and with the endings hidden an ordinary person saw two files of one name; it
rem lives in launcher\ now, and the Studio's folder is the one above
cd /d "%~dp0.."
set "RUACH_HOME_DIR=%CD%"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1
rem HERESY 2649: uv's Python on a fresh Windows trusts no root yet: certifi's bundle for every Python of the Studio
if exist "%RUACH_HOME_DIR%\.venv\Lib\site-packages\certifi\cacert.pem" set "SSL_CERT_FILE=%RUACH_HOME_DIR%\.venv\Lib\site-packages\certifi\cacert.pem"
rem HERESY 3302 (the 2.1.2 Windows VM round 3: a start after an install that stopped went on with a half .venv): the install runs again until
rem it ends whole, by the mark RuachStudio.exe keeps (.venv\ruach-install-done: the version it was for, then the time); a new version too
set "RUACH_INSTALL=0"
if not exist ".venv\Scripts\python.exe" set "RUACH_INSTALL=1"
powershell -NoProfile -Command "if ((Get-Content VERSION -TotalCount 1 -ErrorAction SilentlyContinue) -eq (Get-Content .venv\ruach-install-done -TotalCount 1 -ErrorAction SilentlyContinue)) { exit 0 } else { exit 1 }"
if errorlevel 1 set "RUACH_INSTALL=1"
if "%RUACH_INSTALL%"=="1" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
  if errorlevel 6 (
    echo.
    echo Ruach Studio: one of its Python packages has no version that fits this Studio. This is ours to mend, not your internet line:
    echo please send us logs\install.log, and look at the release page for a fix.
    pause
    exit /b 1
  )
  if errorlevel 1 (
    echo.
    echo Ruach Studio: the install stopped. The lines above say why; start RuachStudio-console.cmd again to go on where it stopped.
    pause
    exit /b 1
  )
  powershell -NoProfile -Command "Set-Content -Encoding ascii .venv\ruach-install-done @((Get-Content VERSION -TotalCount 1), (Get-Date -Format o))"
)
powershell -NoProfile -Command "try { Invoke-WebRequest http://127.0.0.1:41870/health -UseBasicParsing -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
rem HERESY 3593: should the lab be ended from inside (an access violation), Python writes where it stood into logs\lab.log (lab\lab.py)
if errorlevel 1 start "Ruach Studio - lab" /min "%RUACH_HOME_DIR%\.venv\Scripts\python.exe" "%RUACH_HOME_DIR%\lab\lab.py"
rem HERESY 3519: the Radio's keeper, a process of its own: idle until a channel is switched on, and a second one goes away by itself
start "Ruach Studio - radio" /min "%RUACH_HOME_DIR%\.venv\Scripts\python.exe" "%RUACH_HOME_DIR%\lab\radio_keeper.py"
powershell -NoProfile -Command "try { Invoke-WebRequest http://127.0.0.1:7777/hardware -UseBasicParsing -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 start "Ruach Studio - engine" "%RUACH_HOME_DIR%\.venv\Scripts\python.exe" "%~dp0start.py"
echo Waiting for the Studio on http://127.0.0.1:7777 ...
powershell -NoProfile -Command "$t = 0; while ($t -lt 300) { try { Invoke-WebRequest http://127.0.0.1:7777/hardware -UseBasicParsing -TimeoutSec 2 | Out-Null; Start-Process 'http://127.0.0.1:7777'; exit 0 } catch { Start-Sleep 2; $t += 2 } }; Write-Host 'The Studio did not answer in 5 minutes: its window says why.'; exit 1"
endlocal
