@APP@ preview kit (@VERSION@, built @DATE@)
==========================================

an unofficial 32-bit arm build for surface rt (windows rt 8.1) and surface 2 (rt 8.1 or windows 10 15035).
drawing goes through opengl es on angle (venetium's libEGL/libGLESv2): direct3d 9 first, then direct3d 11.

1. copy this folder to the tablet (any folder you can write to).
2. run run.cmd. @APP@ should open its window in a few seconds. open a few files (a sample file is in the kit),
   scroll, zoom, use the menus by finger and by mouse/keyboard if you have one.
   single window: while it runs, drag a second file onto run.cmd (or run "run.cmd yourfile"): it should open as
   a tab in the same window, not a new window.
3. if the window doesn't appear or stays black/white: try run-d3d11.cmd once, then run-log.cmd.
4. close @APP@, run collect.cmd and send me the results folder (zipped). it copies only logs and system info,
   no documents.

setup: @SETUP@

where things go: this kit runs portable (portable.txt beside the exe), so settings, logs and recovery files stay
in the ...Data folder next to @EXE@; delete the kit folder and they are gone. only the small single-instance
file goes to %LOCALAPPDATA%\@LOCAL@. an installed copy (setup) keeps its settings in %APPDATA%\@APP@.
the official app's folders are never touched.
