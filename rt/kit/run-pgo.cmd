@echo off
rem @APP@ PGO kit: starts the COUNTING build of @APP@. It writes what it counted into profiles\ when it exits
rem normally (close its window): count-<process id>.profraw.
setlocal
set "K=%~dp0"
if not exist "%K%profiles" mkdir "%K%profiles"

rem a normal @APP@ that is still running would be handed the file, and nothing would be counted
tasklist /nh /fi "imagename eq @EXE@" 2>nul | "%SystemRoot%\System32\find.exe" /i "@EXE@" >nul
if not errorlevel 1 (
  echo @APP@ is running. Close it first, then run this again.
  pause
  exit /b 1
)

rem self-test: the counting build prints its version and exits; it must have written counts here
set "LLVM_PROFILE_FILE=%K%profiles\selftest.profraw"
"%K%@APP@\@EXE@" --version >nul 2>&1
if not exist "%K%profiles\selftest.profraw" (
  echo The counting @APP@ wrote no counts in the self-test. Please send me a screenshot of this window.
  pause
  exit /b 1
)
del "%K%profiles\selftest.profraw"
echo PGO self-test ok. Starting the counting @APP@...
set "LLVM_PROFILE_FILE=%K%profiles\count-%%p.profraw"
start "" "%K%@APP@\@EXE@" %*
