@echo off
rem @APP@ gpu pilot kit: start @APP@ with the CPU canvas (as in kit 2), to compare with run.cmd's GPU canvas.
set PHOTOCRAFT_CPU_CANVAS=1
start "" "%~dp0@APP@\@EXE@" %*
