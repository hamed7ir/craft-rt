@echo off
rem @APP@ preview kit: start @APP@ (OpenGL ES through ANGLE: Direct3D 9 first, then Direct3D 11).
start "" "%~dp0@APP@\@EXE@" %*
