@echo off
rem @APP@ kit: logs, crash records and system info into results\ (close @APP@ first). No documents are copied.
setlocal
set "R=%~dp0results"
if not exist "%R%" mkdir "%R%"
rem the kit runs portable (portable.txt: settings and logs in a ...Data folder beside the exe); an installed copy
rem keeps them in %APPDATA%
for /d %%d in ("%~dp0@APP@\*Data") do (
  copy /y "%%d\logs\*.log" "%R%\" >nul 2>&1
  copy /y "%%d\*.log" "%R%\" >nul 2>&1
  dir /s "%%d" > "%R%\data-files.txt" 2>&1
)
if exist "%APPDATA%\@DATA@" (
  if not exist "%R%\installed" mkdir "%R%\installed"
  copy /y "%APPDATA%\@DATA@\logs\*.log" "%R%\installed\" >nul 2>&1
  copy /y "%APPDATA%\@DATA@\*.log" "%R%\installed\" >nul 2>&1
  dir /s "%APPDATA%\@DATA@" > "%R%\installed\data-files.txt" 2>&1
)
dir /s "%LOCALAPPDATA%\@LOCAL@" > "%R%\local-files.txt" 2>&1
rem Windows' own record of crashes: faulting module, exception code, address
wevtutil qe Application /q:"*[EventData[Data='@EXE@']]" /c:30 /rd:true /f:text > "%R%\crash-events.txt" 2>&1
for /d %%d in ("%ProgramData%\Microsoft\Windows\WER\ReportArchive\AppCrash_@EXE@*" "%ProgramData%\Microsoft\Windows\WER\ReportQueue\AppCrash_@EXE@*" "%LOCALAPPDATA%\Microsoft\Windows\WER\ReportArchive\AppCrash_@EXE@*" "%LOCALAPPDATA%\Microsoft\Windows\WER\ReportQueue\AppCrash_@EXE@*") do xcopy /e /i /y /q "%%d" "%R%\wer\%%~nxd" >nul 2>&1
rem the NEON self-test's report (run-neon-check.cmd), where the kit has one
if exist "%~dp0neon-check.txt" copy /y "%~dp0neon-check.txt" "%R%\" >nul 2>&1
wevtutil qe Application /q:"*[EventData[Data='neon-check.exe']]" /c:10 /rd:true /f:text > "%R%\neon-check-crash-events.txt" 2>&1
ver > "%R%\windows-version.txt"
systeminfo > "%R%\systeminfo.txt" 2>&1
dir /s "%~dp0@APP@" > "%R%\files.txt" 2>&1
echo Writing dxdiag (takes a minute)...
dxdiag /t "%R%\dxdiag.txt"
echo Done: %R%
pause
