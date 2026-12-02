@echo off
rem @APP@ preview kit: start @APP@ with ANGLE on Direct3D 11 only (CRAFT_ANGLE is read by Craft RT's EGL setup).
set CRAFT_ANGLE=d3d11
start "" "%~dp0@APP@\@EXE@" %*
