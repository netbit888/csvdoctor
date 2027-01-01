@echo off
setlocal
set "APP=%~dp0index.html"
set "APP=%APP:\=/%"
set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" (
  echo Microsoft Edge not found. Please install Edge first.
  pause
  exit /b 1
)
start "" "%EDGE%" --app="file:///%APP%" --window-size=1240,880
exit /b 0
