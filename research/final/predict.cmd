@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0predict.ps1" %*
set "FinalExitCode=%ERRORLEVEL%"
pause
exit /b %FinalExitCode%
