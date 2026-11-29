@echo off
set GIT_TERMINAL_PROMPT=0
set GCM_INTERACTIVE=never
set LOG=%LOCALAPPDATA%\WEEE Platform\git_push.log
git push -q origin HEAD >> "%LOG%" 2>&1
if errorlevel 1 (echo %date% %time% push FAILED >> "%LOG%") else (echo %date% %time% push OK >> "%LOG%")
