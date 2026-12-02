@echo off
rem @APP@ PGO kit: after you closed @APP@: lists the counts in profiles\ and copies its logs beside them.
setlocal
set "K=%~dp0"
if not exist "%K%profiles" (
  echo No profiles folder: start @APP@ with run-pgo.cmd first.
  pause
  exit /b 1
)
rem the counts are written when @APP@ really exits
tasklist /nh /fi "imagename eq @EXE@" 2>nul | "%SystemRoot%\System32\find.exe" /i "@EXE@" >nul
if not errorlevel 1 (
  echo @APP@ is still running, so its counts are not written yet. Close its window, wait a few seconds, then
  echo run this again.
  pause
  exit /b 1
)
rem the kit runs portable: its logs are in the ...Data folder beside the exe
for /d %%d in ("%K%@APP@\*Data") do xcopy /e /i /y /q "%%d\logs" "%K%profiles\logs" >nul 2>&1
ver > "%K%profiles\windows-version.txt"
echo Counts written (one file per run of @APP@, usually several MB):
dir /o-s "%K%profiles\*.profraw"
echo.
echo Zip the profiles folder with 7-Zip RT and send it back.
pause
