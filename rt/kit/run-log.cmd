@echo off
rem @APP@ preview kit: start @APP@ with a detailed log (the OpenGL renderer, frames, files) for collect.cmd.
set RUST_LOG=debug,naga=warn,winit=info,calloop=warn
start "" "%~dp0@APP@\@EXE@" %*
