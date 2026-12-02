@echo off
rem @APP@ kit: the NEON self-test. Runs the NEON code of the crates Craft RT ported to 32-bit Arm against plain
rem scalar code, prints PASS/FAIL and times, and writes neon-check.txt here (collect.cmd picks it up).
cd /d "%~dp0"
neon-check.exe
echo.
echo Report: %~dp0neon-check.txt
pause
