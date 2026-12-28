@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="/console" goto console
if /i "%~1"=="/smart" goto smart
start "" /min "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File "%~dp0Desktop.ps1"
exit /b %errorlevel%
:smart
start "" /min "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File "%~dp0Codex-Profile-Manager.ps1" -Smart
exit /b %errorlevel%
:console
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0Codex-Profile-Manager.ps1"
if errorlevel 1 pause
